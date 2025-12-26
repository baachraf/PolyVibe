# backend/routes/terminal_routes.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, HTTPException
from fastapi.responses import JSONResponse
import json
import logging
from typing import Optional

from services.terminal_service import terminal_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/terminal/test")
async def test_terminal_endpoint():
    """Test if terminal endpoint is working"""
    return {
        "status": "Terminal endpoint is working",
        "active_sessions": len(terminal_service.sessions),
        "available_shells": terminal_service.get_available_shells()
    }


@router.get("/terminal/shells")
async def get_available_shells():
    """Get list of available shells on the system"""
    try:
        shells_info = terminal_service.get_available_shells()
        return {
            "success": True,
            "data": shells_info
        }
    except Exception as e:
        logger.error(f"Error getting available shells: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/terminal/sessions")
async def list_terminal_sessions():
    """List all active terminal sessions"""
    try:
        sessions = terminal_service.list_sessions()
        return {
            "success": True,
            "count": len(sessions),
            "sessions": sessions
        }
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/terminal/session/{session_id}")
async def get_terminal_session_info(session_id: str):
    """Get information about a specific terminal session"""
    try:
        info = terminal_service.get_session_info(session_id)
        if info is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        return {
            "success": True,
            "session_id": session_id,
            "info": info
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/terminal/session/{session_id}")
async def terminate_terminal_session(session_id: str):
    """Terminate a specific terminal session"""
    try:
        info = terminal_service.get_session_info(session_id)
        if info is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        await terminal_service.cleanup_session(session_id)

        return {
            "success": True,
            "message": f"Session {session_id} terminated",
            "session_id": session_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error terminating session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/terminal/session/{session_id}/signal")
async def send_signal_to_session(session_id: str,
                                 signal: str = Query(..., description="Signal to send (SIGINT, SIGTERM)")):
    """Send a signal to a terminal session"""
    try:
        info = terminal_service.get_session_info(session_id)
        if info is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        if signal not in ['SIGINT', 'SIGTERM']:
            raise HTTPException(status_code=400, detail=f"Invalid signal: {signal}. Allowed: SIGINT, SIGTERM")

        await terminal_service.send_signal(session_id, signal)

        return {
            "success": True,
            "message": f"Signal {signal} sent to session {session_id}",
            "session_id": session_id,
            "signal": signal
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending signal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/terminal")
async def websocket_terminal(
        websocket: WebSocket,
        session_id: str = Query(..., description="Session ID"),
        project_root: str = Query(..., description="Project root directory"),
        shell_type: Optional[str] = Query(None, description="Shell type (pwsh, powershell, cmd, bash, zsh)"),
        cols: int = Query(80, description="Terminal columns", ge=20, le=500),
        rows: int = Query(24, description="Terminal rows", ge=10, le=200)
):
    """
    WebSocket endpoint for terminal interaction

    Supports message types:
    - input: Send input to terminal
    - resize: Resize terminal window
    - signal: Send signal (SIGINT, SIGTERM)
    - ping: Heartbeat to keep connection alive
    """
    await websocket.accept()

    logger.info(f"Terminal WebSocket connected for session {session_id} (shell: {shell_type}, size: {cols}x{rows})")

    try:
        # Create terminal session with enhanced parameters
        await terminal_service.create_terminal_session(
            session_id=session_id,
            project_root=project_root,
            websocket=websocket,
            shell_type=shell_type,
            cols=cols,
            rows=rows
        )

        # Get session info to send accurate shell type
        session_info = terminal_service.get_session_info(session_id)
        actual_shell_type = session_info.get('shell_type', 'default') if session_info else 'default'

        # Send initial connection confirmation
        await websocket.send_text(json.dumps({
            'type': 'connected',
            'session_id': session_id,
            'shell_type': actual_shell_type,
            'cols': cols,
            'rows': rows
        }))

        # Handle messages from client
        message_count = 0
        while True:
            try:
                data = await websocket.receive_text()
                message_count += 1

                try:
                    message = json.loads(data)
                    message_type = message.get('type')

                    logger.debug(f"Session {session_id} received message #{message_count}: {message_type}")

                    if message_type == 'input':
                        # Handle terminal input
                        input_data = message.get('data', '')
                        await terminal_service.send_input_to_terminal(session_id, input_data)

                    elif message_type == 'resize':
                        # Handle terminal resize
                        new_cols = message.get('cols', cols)
                        new_rows = message.get('rows', rows)

                        if 20 <= new_cols <= 500 and 10 <= new_rows <= 200:
                            await terminal_service.resize_terminal(session_id, new_cols, new_rows)
                            logger.info(f"Session {session_id} resized to {new_cols}x{new_rows}")
                        else:
                            logger.warning(f"Invalid resize dimensions: {new_cols}x{new_rows}")

                    elif message_type == 'signal':
                        # Handle signal (Ctrl+C, etc.)
                        signal = message.get('signal', 'SIGINT')

                        if signal in ['SIGINT', 'SIGTERM']:
                            await terminal_service.send_signal(session_id, signal)
                            logger.info(f"Signal {signal} sent to session {session_id}")
                        else:
                            logger.warning(f"Invalid signal requested: {signal}")

                    elif message_type == 'ping':
                        # Heartbeat - respond with pong
                        await websocket.send_text(json.dumps({
                            'type': 'pong',
                            'timestamp': message.get('timestamp'),
                            'message_count': message_count
                        }))

                    elif message_type == 'status':
                        # Request session status
                        info = terminal_service.get_session_info(session_id)
                        await websocket.send_text(json.dumps({
                            'type': 'status_response',
                            'info': info
                        }))

                    else:
                        logger.warning(f"Unknown message type received: {message_type}")
                        await websocket.send_text(json.dumps({
                            'type': 'error',
                            'message': f'Unknown message type: {message_type}'
                        }))

                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON received from session {session_id}: {data[:100]}, error: {e}")
                    await websocket.send_text(json.dumps({
                        'type': 'error',
                        'message': 'Invalid JSON format'
                    }))

                except KeyError as e:
                    logger.error(f"Missing key in message from session {session_id}: {e}")
                    await websocket.send_text(json.dumps({
                        'type': 'error',
                        'message': f'Missing required field: {e}'
                    }))

                except Exception as e:
                    logger.error(f"Error processing message for session {session_id}: {e}", exc_info=True)
                    await websocket.send_text(json.dumps({
                        'type': 'error',
                        'message': f'Error processing message: {str(e)}'
                    }))

            except WebSocketDisconnect:
                logger.info(f"Client disconnected from session {session_id}")
                break

    except WebSocketDisconnect:
        logger.info(f"Terminal WebSocket disconnected for session {session_id}")

    except Exception as e:
        logger.error(f"Terminal WebSocket error for session {session_id}: {e}", exc_info=True)
        try:
            await websocket.send_text(json.dumps({
                'type': 'error',
                'message': f'Terminal error: {str(e)}'
            }))
        except:
            pass

    finally:
        # Always cleanup session
        logger.info(f"Cleaning up session {session_id} (processed {message_count} messages)")
        await terminal_service.cleanup_session(session_id)

        try:
            await websocket.close()
        except:
            pass


@router.on_event("shutdown")
async def shutdown_event():
    """Cleanup all terminal sessions on shutdown"""
    logger.info("Shutting down terminal service, cleaning up sessions...")
    session_ids = list(terminal_service.sessions.keys())

    for session_id in session_ids:
        try:
            await terminal_service.cleanup_session(session_id)
        except Exception as e:
            logger.error(f"Error cleaning up session {session_id} during shutdown: {e}")

    logger.info(f"Cleaned up {len(session_ids)} terminal sessions")