# backend/services/terminal_service.py
import asyncio
import os
import platform
import logging
import threading
import queue
import subprocess
import sys
import shutil
from typing import Dict, Optional, List
from fastapi import WebSocket
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import ptyprocess

    HAS_PTYPROCESS = True
except ImportError:
    HAS_PTYPROCESS = False
    logger.warning("ptyprocess not available, using subprocess fallback")

try:
    from winpty import PtyProcess as WinPtyProcess

    HAS_WINPTY = True
except ImportError:
    HAS_WINPTY = False
    if platform.system() == "Windows":
        logger.warning("winpty not available - terminal features will be limited. Install with: pip install pywinpty")


class TerminalService:
    def __init__(self):
        self.sessions: Dict[str, dict] = {}
        self._detect_shells()

    def _detect_shells(self):
        """Detect available shells and their paths"""
        self.available_shells = {}

        if platform.system() == "Windows":
            # Check for PowerShell 7+ (pwsh)
            pwsh_path = shutil.which("pwsh")
            if pwsh_path:
                self.available_shells['pwsh'] = pwsh_path

            # Check for PowerShell 5.1 (powershell)
            ps_path = shutil.which("powershell")
            if ps_path:
                self.available_shells['powershell'] = ps_path

            # Check for cmd
            cmd_path = shutil.which("cmd")
            if cmd_path:
                self.available_shells['cmd'] = cmd_path

            # Default shell
            self.default_shell = self.available_shells.get('pwsh') or \
                                 self.available_shells.get('powershell') or \
                                 self.available_shells.get('cmd')
        else:
            # Unix-like systems
            bash_path = shutil.which("bash")
            if bash_path:
                self.available_shells['bash'] = bash_path

            zsh_path = shutil.which("zsh")
            if zsh_path:
                self.available_shells['zsh'] = zsh_path

            sh_path = shutil.which("sh")
            if sh_path:
                self.available_shells['sh'] = sh_path

            self.default_shell = bash_path or zsh_path or sh_path

        logger.info(f"Available shells: {self.available_shells}")
        logger.info(f"Default shell: {self.default_shell}")

    def _get_shell_config(self, shell_type: Optional[str] = None, use_winpty: bool = False):
        """Get shell command, environment configuration, and actual shell type"""
        is_windows = platform.system() == "Windows"

        if shell_type and shell_type in self.available_shells:
            shell_path = self.available_shells[shell_type]
            actual_shell_type = shell_type
        else:
            shell_path = self.default_shell
            # Detect actual shell type from path
            if is_windows:
                if 'pwsh' in str(shell_path).lower():
                    actual_shell_type = 'pwsh'
                elif 'powershell' in str(shell_path).lower():
                    actual_shell_type = 'powershell'
                else:
                    actual_shell_type = 'cmd'
            else:
                if 'bash' in str(shell_path).lower():
                    actual_shell_type = 'bash'
                elif 'zsh' in str(shell_path).lower():
                    actual_shell_type = 'zsh'
                else:
                    actual_shell_type = 'sh'

        env = os.environ.copy()

        if is_windows:
            if use_winpty:
                # For winpty, use simple commands without complex arguments
                if 'pwsh' in str(shell_path).lower():
                    shell_cmd = [shell_path, '-NoLogo']
                    env['TERM'] = 'xterm-256color'
                elif 'powershell' in str(shell_path).lower():
                    shell_cmd = [shell_path, '-NoLogo']
                    env['TERM'] = 'xterm-256color'
                else:
                    shell_cmd = [shell_path, "/K", "chcp 65001 >nul"]
                    env['TERM'] = 'xterm'
            else:
                # For subprocess, use simple interactive commands
                if 'pwsh' in str(shell_path).lower():
                    shell_cmd = [shell_path, '-NoLogo']
                    env['TERM'] = 'xterm-256color'
                elif 'powershell' in str(shell_path).lower():
                    shell_cmd = [shell_path, '-NoLogo']
                    env['TERM'] = 'xterm-256color'
                else:
                    shell_cmd = [shell_path, "/K", "chcp 65001 >nul"]
                    env['TERM'] = 'xterm'
        else:
            # Unix-like systems
            shell_cmd = [shell_path, "--login", "-i"]
            env.update({
                'TERM': 'xterm-256color',
                'COLORTERM': 'truecolor',
                'LANG': 'en_US.UTF-8',
                'LC_ALL': 'en_US.UTF-8',
                'PS1': r'\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\]\$ ',
            })

        return shell_cmd, env, actual_shell_type

    async def create_terminal_session(
            self,
            session_id: str,
            project_root: str,
            websocket: WebSocket,
            shell_type: Optional[str] = None,
            cols: int = 80,
            rows: int = 24
    ):
        """Create a new terminal session with proper PTY handling"""
        try:
            project_path = Path(project_root).resolve()
            if not project_path.is_dir():
                raise ValueError(f"Project root does not exist: {project_root}")

            is_windows = platform.system() == "Windows"
            use_pty = not is_windows and HAS_PTYPROCESS
            use_winpty = is_windows and HAS_WINPTY

            shell_cmd, env, actual_shell_type = self._get_shell_config(shell_type, use_winpty)

            process = None
            stdin = None
            stdout = None

            if use_pty:
                # Use ptyprocess for proper PTY handling on Unix systems
                process = ptyprocess.PtyProcess.spawn(
                    shell_cmd,
                    cwd=str(project_path),
                    env=env,
                    dimensions=(rows, cols)
                )
                stdin = process
                stdout = process
            elif use_winpty:
                # Use winpty for proper PTY handling on Windows
                logger.info(f"Using winpty for Windows PTY support - cmd: {shell_cmd}")

                try:
                    # Try passing the full command list (like ptyprocess)
                    process = WinPtyProcess.spawn(
                        shell_cmd,
                        dimensions=(cols, rows),
                        cwd=str(project_path),
                        env=env
                    )

                    stdin = process
                    stdout = process
                    logger.info(f"Winpty process created successfully")
                except Exception as e:
                    logger.error(f"Failed to create winpty process: {e}", exc_info=True)
                    # Fall back to subprocess if winpty fails
                    use_winpty = False
                    logger.info("Falling back to subprocess for terminal")
                    # process remains None, will be created below

            # If process not created yet (Windows without winpty, or winpty failed)
            if process is None:
                # Fallback for Windows or if ptyprocess is not available
                startupinfo = None
                creationflags = 0

                if is_windows:
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW

                process = subprocess.Popen(
                    shell_cmd,
                    cwd=str(project_path),
                    env=env,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=0,
                    startupinfo=startupinfo,
                    creationflags=creationflags,
                    text=False
                )
                stdin = process.stdin
                stdout = process.stdout

            output_queue = queue.Queue(maxsize=1000)
            stop_event = threading.Event()

            self.sessions[session_id] = {
                'process': process,
                'websocket': websocket,
                'project_root': str(project_path),
                'output_queue': output_queue,
                'stop_event': stop_event,
                'stdin': stdin,
                'stdout': stdout,
                'use_pty': use_pty or use_winpty,
                'use_winpty': use_winpty,
                'messages_sent': 0,
                'shell_type': actual_shell_type,
                'is_windows': is_windows,
                'cols': cols,
                'rows': rows
            }

            # Start output reading thread
            stdout_thread = threading.Thread(
                target=self._read_output,
                args=(stdout, output_queue, session_id, stop_event, use_pty),
                daemon=True
            )
            stdout_thread.start()

            # Start output sender task
            asyncio.create_task(self._send_output_to_websocket(session_id))

            logger.info(
                f"Terminal session created: {session_id} in {project_path} "
                f"(shell: {shell_cmd[0]}, type: {actual_shell_type}, use_pty: {use_pty}, use_winpty: {use_winpty}, size: {cols}x{rows})"
            )
            return session_id

        except Exception as e:
            logger.error(f"Failed to create terminal session: {e}", exc_info=True)
            await self.cleanup_session(session_id)
            raise

    def _read_output(self, pipe, output_queue, session_id, stop_event, use_pty):
        """Read output from pipe in a separate thread with improved buffering"""
        buffer = b''
        try:
            logger.info(f"Starting output reading thread for session {session_id}")
            while not stop_event.is_set():
                try:
                    session = self.sessions.get(session_id)
                    if not session:
                        break

                    # Check if process is still alive
                    use_pty_like = session.get('use_pty', False)
                    if use_pty_like:
                        # For PTY and winpty - use isalive()
                        if not session['process'].isalive():
                            logger.info(f"PTY/Winpty process for session {session_id} has terminated")
                            break
                    else:
                        # For subprocess - use poll()
                        if session['process'].poll() is not None:
                            logger.info(f"Process for session {session_id} has terminated")
                            break

                    # Read with small chunks for better responsiveness
                    chunk_size = 4096 if use_pty else 1024
                    data = pipe.read(chunk_size)

                    if data:
                        # Handle both bytes and strings (winpty returns strings)
                        if isinstance(data, str):
                            data = data.encode('utf-8', errors='replace')

                        buffer += data

                        # Try to decode as much as possible while keeping incomplete sequences
                        # Process buffer in a loop to extract complete UTF-8 sequences
                        while buffer:
                            try:
                                # Try to decode the entire buffer
                                decoded = buffer.decode('utf-8')
                                # Success - entire buffer is valid UTF-8
                                output_queue.put(buffer)
                                buffer = b''
                                break
                            except UnicodeDecodeError as e:
                                # Incomplete UTF-8 sequence at the end
                                # Find the last valid byte position
                                error_pos = e.start
                                if error_pos > 0:
                                    # We have at least some valid UTF-8
                                    valid_part = buffer[:error_pos]
                                    output_queue.put(valid_part)
                                    buffer = buffer[error_pos:]
                                else:
                                    # No valid UTF-8 yet, wait for more data
                                    # But if buffer is getting too large, send it anyway
                                    if len(buffer) > 4096:
                                        # Send with replacement for invalid bytes
                                        output_queue.put(buffer)
                                        buffer = b''
                                    break
                    else:
                        # Pipe closed
                        if buffer:
                            output_queue.put(buffer)
                        logger.info(f"Pipe closed for session {session_id}")
                        break

                except (OSError, EOFError, IOError, ValueError) as e:
                    if buffer:
                        output_queue.put(buffer)
                    logger.info(f"Read operation ended for session {session_id}: {e}")
                    break
                except Exception as e:
                    logger.error(f"Unexpected error in read thread for session {session_id}: {e}", exc_info=True)
                    break
        finally:
            if buffer:
                output_queue.put(buffer)
            logger.info(f"Output reading thread stopped for session {session_id}")
            stop_event.set()

    async def _send_output_to_websocket(self, session_id: str):
        """Send output from queue to WebSocket with low latency for interactive use"""
        session = self.sessions.get(session_id)
        if not session:
            return

        websocket = session['websocket']
        output_queue = session['output_queue']
        stop_event = session['stop_event']
        batch_buffer = []
        last_send_time = asyncio.get_event_loop().time()
        last_activity_time = last_send_time

        try:
            logger.info(f"Starting output sender for session {session_id}")
            while not stop_event.is_set():
                try:
                    # Try to get output with very short timeout for low latency
                    try:
                        output = output_queue.get(timeout=0.01)  # Reduced from 0.05
                        if output:
                            batch_buffer.append(output)
                            last_activity_time = asyncio.get_event_loop().time()
                    except queue.Empty:
                        pass

                    current_time = asyncio.get_event_loop().time()

                    # Send immediately for interactive feel:
                    # 1. If we have any data and it's been > 10ms since last send
                    # 2. OR if buffer is getting large (> 5 items)
                    # 3. OR if we have data and no activity for 20ms (flush)
                    if batch_buffer and (
                            current_time - last_send_time >= 0.01 or  # Reduced from 0.05
                            len(batch_buffer) >= 5 or  # Reduced from 10
                            (batch_buffer and current_time - last_activity_time >= 0.02)
                    ):
                        # Combine all buffered output
                        combined = b''.join(batch_buffer)
                        try:
                            text_output = combined.decode('utf-8', errors='replace')
                            await websocket.send_text(text_output)
                            session['messages_sent'] += 1

                            logger.debug(f"Sent {len(text_output)} chars to WebSocket for session {session_id}")

                            batch_buffer.clear()
                            last_send_time = current_time
                        except Exception as e:
                            if "WebSocket is not connected" in str(e):
                                logger.info(f"WebSocket disconnected for session {session_id}, stopping sender")
                                break
                            logger.warning(f"Failed to send WebSocket message for session {session_id}: {e}")
                            # Clear buffer on error to prevent buildup
                            batch_buffer.clear()
                    else:
                        await asyncio.sleep(0.001)  # Reduced from 0.01

                except asyncio.CancelledError:
                    break
                except Exception as e:
                    if "WebSocket is not connected" not in str(e):
                        logger.error(f"Error in output sender for session {session_id}: {e}")
                    # Don't break - continue trying to send
                    await asyncio.sleep(0.01)
        finally:
            # Send any remaining buffered data
            if batch_buffer:
                try:
                    combined = b''.join(batch_buffer)
                    text_output = combined.decode('utf-8', errors='replace')
                    await websocket.send_text(text_output)
                except:
                    pass
            logger.info(f"Output sender task stopped for session {session_id}")

    async def send_input_to_terminal(self, session_id: str, data: str):
        """Send input to terminal with proper handling for different shells"""
        session = self.sessions.get(session_id)
        if not session:
            logger.error(f"Session {session_id} not found for input")
            return

        process = session['process']
        stdin = session['stdin']
        use_pty = session['use_pty']
        is_windows = session['is_windows']
        use_winpty = session.get('use_winpty', False)

        try:
            # Check if process is alive
            is_alive = (use_pty and process.isalive()) or (not use_pty and process.poll() is None)
            if not is_alive:
                logger.error(f"Terminal process {session_id} is not running")
                await self.cleanup_session(session_id)
                return

            if use_winpty:
                # For winpty, write strings directly
                stdin.write(data)
            elif use_pty:
                # For PTY (Unix), pass data through directly as bytes/string
                stdin.write(data)
            else:
                # For non-PTY subprocess (Windows without winpty)
                if is_windows:
                    # Handle special keys for Windows shells
                    if data == '\r':
                        stdin.write(b'\r\n')
                    elif data == '\x7f':
                        stdin.write(b'\b')
                    elif data == '\x03':
                        stdin.write(b'\x03')
                    elif data == '\x04':
                        stdin.write(b'\x04')
                    elif data == '\t':
                        stdin.write(b'\t')
                    else:
                        stdin.write(data.encode('utf-8', errors='replace'))
                else:
                    if data == '\r':
                        stdin.write(b'\n')
                    else:
                        stdin.write(data.encode('utf-8', errors='replace'))

                stdin.flush()

        except (BrokenPipeError, OSError) as e:
            logger.error(f"Pipe error sending input to terminal {session_id}: {e}")
            await self.cleanup_session(session_id)
        except Exception as e:
            logger.error(f"Error sending input to terminal {session_id}: {e}", exc_info=True)
            await self.cleanup_session(session_id)

    async def resize_terminal(self, session_id: str, cols: int, rows: int):
        """Resize terminal window"""
        session = self.sessions.get(session_id)
        if not session:
            return

        session['cols'] = cols
        session['rows'] = rows

        if session.get('use_winpty'):
            try:
                session['process'].setwinsize(rows, cols)
                logger.info(f"Terminal resized to {cols}x{rows} for session {session_id}")
            except Exception as e:
                logger.debug(f"Could not resize terminal {session_id}: {e}")
        elif session['use_pty'] and HAS_PTYPROCESS:
            try:
                session['process'].setwinsize(rows, cols)
                logger.info(f"Terminal resized to {cols}x{rows} for session {session_id}")
            except Exception as e:
                logger.debug(f"Could not resize terminal {session_id}: {e}")
        else:
            logger.debug(f"Resize not fully supported for non-PTY session {session_id}")

    async def send_signal(self, session_id: str, signal: str):
        """Send signal to terminal process (Ctrl+C, etc.)"""
        session = self.sessions.get(session_id)
        if not session:
            return

        process = session['process']

        try:
            if signal == 'SIGINT':
                if session['is_windows']:
                    try:
                        session['stdin'].write(b'\x03')
                        session['stdin'].flush()
                    except:
                        import signal as sig
                        import os
                        try:
                            os.kill(process.pid, sig.CTRL_C_EVENT)
                        except:
                            process.send_signal(sig.CTRL_BREAK_EVENT)
                else:
                    import signal as sig
                    process.kill(sig.SIGINT)
            elif signal == 'SIGTERM':
                process.terminate()

            logger.info(f"Sent signal {signal} to session {session_id}")
        except Exception as e:
            logger.error(f"Error sending signal {signal} to session {session_id}: {e}")

    async def cleanup_session(self, session_id: str):
        """Clean up terminal session"""
        session = self.sessions.pop(session_id, None)
        if not session:
            return

        try:
            session['stop_event'].set()
            process = session['process']

            # Close stdin first
            try:
                if session['stdin'] and hasattr(session['stdin'], 'close'):
                    session['stdin'].close()
            except:
                pass

            # Check if process is still running
            is_running = (session['use_pty'] and process.isalive()) or \
                         (not session['use_pty'] and process.poll() is None)

            if is_running:
                try:
                    process.terminate()

                    if session['use_pty']:
                        # For PTY/winpty processes
                        try:
                            process.wait(timeout=2)
                        except:
                            pass
                    else:
                        # For subprocess
                        process.wait(timeout=2)
                except (subprocess.TimeoutExpired, Exception):
                    try:
                        process.kill()
                        if not session['use_pty']:
                            process.wait(timeout=1)
                    except:
                        pass

            logger.info(f"Terminal session cleaned up: {session_id}")
        except Exception as e:
            logger.error(f"Error cleaning up terminal session {session_id}: {e}", exc_info=True)

    def get_session_info(self, session_id: str) -> Optional[dict]:
        """Get information about a terminal session"""
        session = self.sessions.get(session_id)
        if session:
            process = session['process']
            active = (session['use_pty'] and process.isalive()) or \
                     (not session['use_pty'] and process.poll() is None)
            return {
                'project_root': session['project_root'],
                'active': active,
                'use_pty': session['use_pty'],
                'shell_type': session['shell_type'],
                'is_windows': session['is_windows'],
                'messages_sent': session.get('messages_sent', 0),
                'cols': session.get('cols', 80),
                'rows': session.get('rows', 24)
            }
        return None

    def list_sessions(self) -> List[dict]:
        """List all active terminal sessions"""
        return [
            {
                'session_id': sid,
                **self.get_session_info(sid)
            }
            for sid in self.sessions.keys()
        ]

    def get_available_shells(self) -> dict:
        """Get available shells on the system"""
        return {
            'shells': self.available_shells,
            'default': self.default_shell,
            'platform': platform.system()
        }


# Global instance
terminal_service = TerminalService()