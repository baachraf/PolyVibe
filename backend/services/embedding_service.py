import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional, Tuple
import logging
import time
from pathlib import Path
import tiktoken
import json
import shutil
import fnmatch
from collections import defaultdict
import re
import difflib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from tree_sitter import Parser
    from tree_sitter_languages import get_language

    TREE_SITTER_AVAILABLE = True
    logger.info(f"Tree-sitter is available.")
except ImportError as e:
    TREE_SITTER_AVAILABLE = False
    logger.warning(f"Tree-sitter not available: {e}. Falling back to naive chunking.")

# Import Vue parser helper
try:
    from .vue_parser import VueParser

    VUE_PARSER_AVAILABLE = True
except ImportError:
    VUE_PARSER_AVAILABLE = False
    logger.warning("VueParser not available, Vue parsing will be limited")

# Import user storage service
from .user_storage_service import UserStorageService

# A mapping of file extensions to their Tree-sitter language and S-expression queries.
LANGUAGE_CONFIG = {
    '.py': {
        'language': 'python',
        'query': """
            (function_definition) @function
            (class_definition) @class
        """,
        'get_name': lambda node, source_code: (
            node.child_by_field_name('name').text.decode('utf8')
            if node.child_by_field_name('name') else 'anonymous'
        ),
        'get_type': lambda node: 'function' if node.type == 'function_definition' else 'class'
    },
    '.js': {
        'language': 'javascript',
        'query': """
            (function_declaration) @function
            (method_definition) @method
            (class_declaration) @class
            (arrow_function) @arrow_function
            (variable_declarator
              value: (arrow_function)) @named_arrow
        """,
        'get_name': lambda node, source_code: (
            node.child_by_field_name('name').text.decode('utf8')
            if node.child_by_field_name('name') else (
                node.child_by_field_name('property').text.decode('utf8')
                if node.child_by_field_name('property') else 'anonymous'
            )
        ),
        'get_type': lambda node: node.type
    },
    '.ts': {
        'language': 'typescript',
        'query': """
            (function_declaration) @function
            (method_signature) @method_sig
            (method_definition) @method
            (class_declaration) @class
            (interface_declaration) @interface
            (type_alias_declaration) @type_alias
            (arrow_function) @arrow_function
        """,
        'get_name': lambda node, source_code: (
            node.child_by_field_name('name').text.decode('utf8')
            if node.child_by_field_name('name') else (
                node.child_by_field_name('property').text.decode('utf8')
                if node.child_by_field_name('property') else 'anonymous'
            )
        ),
        'get_type': lambda node: node.type
    },
    '.vue': {
        'language': 'vue',  # Special handling
        'custom_parser': True,
        'get_name': lambda node, source_code: 'vue_component',
        'get_type': lambda node: 'vue_component'
    },
}


def _get_text_chunks(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Splits text into chunks of a specified size with overlap using tiktoken."""
    if not text:
        return []
    try:
        encoding = tiktoken.get_encoding("cl100k_base")
    except Exception:
        encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
    
    tokens = encoding.encode(text)
    chunks = []
    for i in range(0, len(tokens), chunk_size - chunk_overlap):
        chunk_tokens = tokens[i:i + chunk_size]
        chunk_text = encoding.decode(chunk_tokens)
        chunks.append(chunk_text)
    return chunks

def _create_contextual_chunks(content: str, file_path: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """
    Creates overlapping text chunks with a prepended context header.
    This ensures the embedding for each chunk is strongly associated with the file's name and path.
    """
    filename = os.path.basename(file_path)
    tokenized_filename = ' '.join(tokenize_identifier(filename))

    # The header contains the most important context.
    context_header = f"[CONTEXT: File Path: {filename} | Keywords: {tokenized_filename}]\n\n"

    text_chunks = _get_text_chunks(content, chunk_size, chunk_overlap)
    
    if not text_chunks:
        return [context_header] # Return at least the header

    contextual_chunks = [context_header + chunk for chunk in text_chunks]
    return contextual_chunks


def _get_status_file_path(session_id: str) -> str:
    user_storage = UserStorageService()
    embeddings_path = user_storage.get_embedding_path(session_id)
    return str(embeddings_path / "indexing_status.json")


def _save_status(session_id: str):
    """Saves the current indexing status to a file."""
    user_storage = UserStorageService()
    if session_id in indexing_status:
        status_file = _get_status_file_path(session_id)
        os.makedirs(os.path.dirname(status_file), exist_ok=True)
        with open(status_file, 'w') as f:
            json.dump(indexing_status[session_id], f)


def _load_status(session_id: str):
    """Loads indexing status from a file if it exists."""
    user_storage = UserStorageService()
    status_file = _get_status_file_path(session_id)
    if os.path.exists(status_file):
        with open(status_file, 'r') as f:
            indexing_status[session_id] = json.load(f)


# In-memory state management
indexing_status: Dict[str, Dict[str, Any]] = {}

# Model and DB Client Initialization
models: Dict[str, SentenceTransformer] = {}


def get_model(model_name: str = 'all-MiniLM-L6-v2') -> SentenceTransformer:
    """Returns a singleton instance of the SentenceTransformer model."""
    if model_name not in models:
        logger.info(f"Loading SentenceTransformer model '{model_name}'...")
        models[model_name] = SentenceTransformer(model_name)
        logger.info(f"Model '{model_name}' loaded.")
    return models[model_name]


# Global dictionary to cache ChromaDB clients per session
_chroma_clients: Dict[str, chromadb.Client] = {}

def get_chroma_client(session_id: str) -> chromadb.Client:
    """Returns a persistent ChromaDB client for the given session."""
    if session_id not in _chroma_clients:
        user_storage = UserStorageService()
        db_path = str(user_storage.get_embedding_path(session_id))
        _chroma_clients[session_id] = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(allow_reset=True)
        )
    return _chroma_clients[session_id]

def close_chroma_client(session_id: str) -> None:
    """Close and remove the ChromaDB client for the given session."""
    if session_id in _chroma_clients:
        try:
            # ChromaDB clients don't have an explicit close method, but we can remove the reference
            # The underlying SQLite connection should close when the object is garbage collected
            client = _chroma_clients.pop(session_id)
            del client
            logger.info(f"Closed ChromaDB client for session {session_id}")
        except Exception as e:
            logger.error(f"Error closing ChromaDB client for session {session_id}: {e}")


def get_available_models() -> List[str]:
    """Returns a list of available sentence transformer models."""
    # No longer reading from config file - just return default models
    return [
        'all-MiniLM-L6-v2',
        'multi-qa-MiniLM-L6-cos-v1',
        'all-mpnet-base-v2',
    ]


def _get_text_chunks(text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Splits text into chunks of a specified size with overlap."""
    if not text:
        return []

    try:
        encoding = tiktoken.get_encoding("cl100k_base")
    except Exception:
        encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")

    tokens = encoding.encode(text)

    chunks = []
    for i in range(0, len(tokens), chunk_size - chunk_overlap):
        chunk_tokens = tokens[i:i + chunk_size]
        chunk_text = encoding.decode(chunk_tokens)
        chunks.append(chunk_text)

    return chunks


def _update_progress(session_id: str, progress: float, message: str):
    _update_status(session_id, 'Indexing', progress, message)


# Public Functions

def is_indexing(session_id: str) -> bool:
    """Check if a session is currently being indexed."""
    return indexing_status.get(session_id, {}).get('status') == 'Indexing'


def get_status(session_id: str) -> Optional[Dict[str, Any]]:
    """Get the indexing status for a session by reading it from the status file."""
    _load_status(session_id)
    return indexing_status.get(session_id)


def stop_indexing(session_id: str):
    """Sets a flag to stop the current indexing process."""
    if session_id in indexing_status and indexing_status[session_id].get('status') == 'Indexing':
        indexing_status[session_id]['should_stop'] = True
        logger.info(f"Stop request received for session {session_id}")


def is_indexed(session_id: str) -> bool:
    """Check if a session has been successfully indexed."""
    return indexing_status.get(session_id, {}).get('status') == 'Indexed'


def index_project(session_id: str, project_root: str, model: str = 'all-MiniLM-L6-v2', chunk_size: int = 512,
                  chunk_overlap: int = 50, incremental: bool = True, embedding_ignore_patterns: List[str] = None):
    """The main function to handle indexing of a session's codebase with incremental support.
    
    Args:
        session_id: The session identifier
        project_root: Root path of the project
        model: The embedding model to use
        chunk_size: Size of text chunks
        chunk_overlap: Overlap between chunks
        incremental: Whether to do incremental indexing
        embedding_ignore_patterns: List of patterns to ignore (from session settings)
    """
    normalized_project_root = normalize_project_root(project_root)
    project_id = _project_root_to_id(normalized_project_root)

    status = get_status(session_id)
    can_do_incremental = (
            incremental and
            status and
            status.get('status') == 'Indexed' and
            status.get('model') == model and
            status.get('chunk_size') == chunk_size and
            not is_index_stale(session_id, normalized_project_root)
    )

    if can_do_incremental:
        _index_project_incremental(session_id, normalized_project_root, model, chunk_size, chunk_overlap, status, embedding_ignore_patterns)
    else:
        _index_project_full(session_id, normalized_project_root, model, chunk_size, chunk_overlap, embedding_ignore_patterns)


def _index_project_full(session_id: str, project_root: str, model: str, chunk_size: int, chunk_overlap: int, embedding_ignore_patterns: List[str] = None):
    """Full re-indexing of the entire project."""
    project_id = _project_root_to_id(project_root)
    logger.info(f"Starting FULL indexing for session: {session_id}, project: {project_root}")

    _update_status(session_id, 'Indexing', 0, "Initializing full index...", model=model, chunk_size=chunk_size)

    try:
        try:
            get_chroma_client(session_id).delete_collection(name=project_id)
            logger.info(f"Cleared existing collection for {project_id}")
        except Exception as e:
            logger.info(f"No existing collection to clear: {e}")

        collection = get_chroma_client(session_id).get_or_create_collection(name=project_id)

        files_to_index = _get_files_to_index(project_root, embedding_ignore_patterns)
        if not files_to_index:
            _update_status(session_id, 'Indexed', 100, "No files found to index.", model=model, chunk_size=chunk_size)
            return

        total_files = len(files_to_index)
        logger.info(f"Found {total_files} files for full indexing.")

        all_chunks = []
        all_metadatas = []
        indexed_files = {}
        chunking_stats = {'ast': 0, 'fallback': 0, 'vue': 0}

        for i, file_path in enumerate(files_to_index):
            if indexing_status.get(session_id, {}).get('should_stop'):
                logger.warning(f"Indexing stopped by user for session {session_id}")
                _update_status(session_id, 'Stopped', (i / total_files) * 100 if total_files > 0 else 0,
                               "Indexing was stopped by the user.")
                return
            try:
                content = Path(file_path).read_text(encoding='utf-8')
                file_chunks = _create_contextual_chunks(content, file_path, chunk_size, chunk_overlap)
                chunking_method = "Context-Rich"

                for j, chunk in enumerate(file_chunks):
                    all_chunks.append(chunk)
                    all_metadatas.append({
                        'source': file_path,
                        'chunk_num': j,
                        'project_id': project_id,
                        'session_id': session_id,  # Add session id to metadata
                        'file_type': Path(file_path).suffix,
                        'chunk_type': chunking_method
                    })

                indexed_files[file_path] = os.path.getmtime(file_path)

            except Exception as e:
                logger.warning(f"Could not read or chunk file {file_path}: {e}")

        total_chunks_to_process = len(all_chunks)
        if total_chunks_to_process == 0:
            _update_status(session_id, 'Indexed', 100, "No content to index.", model=model, chunk_size=chunk_size,
                           chunking_stats=chunking_stats)
            return

        logger.info(f"Generated {total_chunks_to_process} chunks. Generating embeddings...")

        embedding_model = get_model(model)
        embedding_batch_size = 32

        chunks_processed = 0
        for i in range(0, total_chunks_to_process, embedding_batch_size):
            if indexing_status.get(session_id, {}).get('should_stop'):
                logger.warning(f"Indexing stopped by user for session {session_id}")
                _update_status(session_id, 'Stopped', current_progress, "Indexing was stopped by the user.")
                return
            batch_num = (i // embedding_batch_size) + 1
            total_batches = (total_chunks_to_process + embedding_batch_size - 1) // embedding_batch_size

            current_progress = (chunks_processed / total_chunks_to_process) * 100
            _update_progress(session_id, min(current_progress, 99),
                             f"Embedding chunk batch {batch_num}/{total_batches}")

            batch_chunks = all_chunks[i:i + embedding_batch_size]
            batch_metadatas = all_metadatas[i:i + embedding_batch_size]

            embeddings = embedding_model.encode(batch_chunks, show_progress_bar=False).tolist()
            ids = [f"{project_id}_{int(time.time() * 1000)}_{i + j}" for j in range(len(batch_chunks))]

            collection.add(embeddings=embeddings, documents=batch_chunks, metadatas=batch_metadatas, ids=ids)
            logger.info(f"Indexed batch {batch_num}/{total_batches}")
            chunks_processed += len(batch_chunks)

        final_message = (
            f"Indexed {total_files} files ({chunking_stats['ast']} AST, {chunking_stats['vue']} Vue, {chunking_stats['fallback']} Fallback). "
            f"Total chunks: {len(all_chunks)}."
        )
        _update_status(session_id, 'Indexed', 100,
                       final_message,
                       last_indexed=time.time(),
                       files=indexed_files,
                       model=model,
                       chunk_size=chunk_size,
                       chunking_stats=chunking_stats)
        logger.info(f"Finished FULL indexing for session: {session_id}, project: {project_id}")

    except Exception as e:
        logger.error(f"Full indexing failed for session {session_id}: {e}", exc_info=True)
        _update_status(session_id, 'Error', 100, str(e), model=model, chunk_size=chunk_size)


def _detect_file_changes(project_root: str, last_indexed_files: Dict[str, float], embedding_ignore_patterns: List[str] = None) -> Tuple[
    List[str], List[str], List[str]]:
    """Detect which files have been added, modified, or deleted since last indexing."""
    current_files = {file_path: os.path.getmtime(file_path) for file_path in _get_files_to_index(project_root, embedding_ignore_patterns)}
    last_files = last_indexed_files or {}

    deleted_files = [file_path for file_path in last_files if file_path not in current_files]
    modified_files = [
        file_path for file_path in current_files
        if file_path in last_files and current_files[file_path] > last_files[file_path]
    ]
    new_files = [file_path for file_path in current_files if file_path not in last_files]

    logger.info(f"Change detection: {len(new_files)} new, {len(modified_files)} modified, {len(deleted_files)} deleted")
    return new_files, modified_files, deleted_files


def _remove_files_from_index(session_id: str, project_root: str, file_paths: List[str]):
    """Remove chunks for specific files from the ChromaDB index."""
    if not file_paths:
        return

    project_id = _project_root_to_id(project_root)
    try:
        collection = get_chroma_client(session_id).get_collection(name=project_id)

        for file_path in file_paths:
            collection.delete(where={'source': file_path})

        logger.info(f"Removed {len(file_paths)} files from index: {[Path(f).name for f in file_paths]}")
    except Exception as e:
        logger.error(f"Failed to remove files from index: {e}")


def _index_single_file(session_id: str, project_root: str, model: str, chunk_size: int, chunk_overlap: int,
                       file_path: str, updated_files: Dict[str, float]) -> Tuple[int, Dict[str, float]]:
    """Helper function to index a single file and return chunks added and updated mtimes."""
    project_id = _project_root_to_id(project_root)
    collection = get_chroma_client(session_id).get_collection(name=project_id)
    embedding_model = get_model(model)

    try:
        collection.delete(where={'source': file_path})

        content = Path(file_path).read_text(encoding='utf-8')
        file_chunks = _create_contextual_chunks(content, file_path, chunk_size, chunk_overlap)

        if file_chunks:
            embeddings = embedding_model.encode(file_chunks, show_progress_bar=False).tolist()
            metadatas = [{
                'source': file_path,
                'chunk_num': j,
                'project_id': project_id,
                'session_id': session_id,
                'file_type': Path(file_path).suffix
            } for j in range(len(file_chunks))]

            ids = [f"{project_id}_{int(time.time() * 1000)}_{j}" for j in range(len(file_chunks))]
            collection.add(embeddings=embeddings, documents=file_chunks, metadatas=metadatas, ids=ids)

            updated_files[file_path] = os.path.getmtime(file_path)

            return len(file_chunks), {file_path: updated_files[file_path]}

    except Exception as e:
        logger.warning(f"Could not index file {file_path}: {e}")

    return 0, {}


def _index_files_incremental(session_id: str, project_root: str, model: str, chunk_size: int, chunk_overlap: int,
                             files_to_index: List[str], existing_files: Dict[str, float]) -> Tuple[
    int, Dict[str, float]]:
    """Index only the specified files and return the count of chunks added and updated file mtimes."""
    project_id = _project_root_to_id(project_root)
    collection = get_chroma_client(session_id).get_collection(name=project_id)
    embedding_model = get_model(model)

    total_chunks = 0
    updated_files = existing_files.copy()

    for i, file_path in enumerate(files_to_index):
        file_chunks_count, file_mtimes = _index_single_file(
            session_id, project_root, model, chunk_size, chunk_overlap, file_path, updated_files
        )
        total_chunks += file_chunks_count
        updated_files.update(file_mtimes)

    return total_chunks, updated_files


def _index_project_incremental(session_id: str, project_root: str, model: str, chunk_size: int, chunk_overlap: int,
                               last_status: Dict[str, Any], embedding_ignore_patterns: List[str] = None):
    """Incremental indexing - only process changed files."""
    project_id = _project_root_to_id(project_root)
    logger.info(f"Starting INCREMENTAL indexing for session: {session_id}, project: {project_root}")

    _update_status(session_id, 'Indexing', 0, "Detecting changes...", model=model, chunk_size=chunk_size)

    try:
        if indexing_status.get(session_id, {}).get('should_stop'):
            logger.warning(f"Incremental indexing stopped by user for session {session_id}")
            _update_status(session_id, 'Stopped', 0, "Indexing was stopped by the user.")
            return
        last_files = last_status.get('files', {})
        new_files, modified_files, deleted_files = _detect_file_changes(project_root, last_files, embedding_ignore_patterns)

        chunks_added = 0
        updated_files = last_files.copy()

        if not any([new_files, modified_files, deleted_files]):
            logger.info("No changes detected - index is up to date")
            _update_status(session_id, 'Indexed', 100, "Index is already up to date.",
                           files=last_files,
                           model=model,
                           chunk_size=chunk_size,
                           last_indexed=time.time())
            return

        files_to_process = new_files + modified_files
        total_work_units = len(deleted_files) + len(files_to_process)
        if total_work_units == 0:
            logger.info("No changes detected - index is up to date")
            _update_status(session_id, 'Indexed', 100, "Index is already up to date.",
                           files=last_files,
                           model=model,
                           chunk_size=chunk_size,
                           last_indexed=time.time())
            return
        completed_work_units = 0

        if deleted_files:
            _update_progress(session_id, (completed_work_units / total_work_units) * 100,
                             f"Removing {len(deleted_files)} deleted files...")
            _remove_files_from_index(session_id, project_root, deleted_files)
            completed_work_units += len(deleted_files)

        if not files_to_process:
            updated_files = {k: v for k, v in last_files.items() if k not in deleted_files}
            _update_status(session_id, 'Indexed', 100,
                           f"Removed {len(deleted_files)} deleted files. Index updated.",
                           files=updated_files,
                           model=model,
                           chunk_size=chunk_size,
                           last_indexed=time.time())
            return

        total_files = len(files_to_process)
        logger.info(f"Processing {len(new_files)} new and {len(modified_files)} modified files")

        chunks_added = 0
        updated_files = last_files.copy()

        for deleted_file in deleted_files:
            updated_files.pop(deleted_file, None)

        if files_to_process:
            current_progress = (completed_work_units / total_work_units) * 100
            _update_progress(session_id, current_progress, f"Indexing {len(files_to_process)} new/modified files...")

            chunks_added_current_batch, updated_files = _index_files_incremental(
                session_id, project_root, model, chunk_size, chunk_overlap, files_to_process, updated_files
            )
            chunks_added += chunks_added_current_batch
            completed_work_units += len(files_to_process)

        _update_progress(session_id, 100, "Finalizing index...")

        _update_status(session_id, 'Indexed', 100,
                       f"Incremental update complete: {chunks_added} chunks from {len(files_to_process)} files, "
                       f"removed {len(deleted_files)} deleted files.",
                       last_indexed=time.time(),
                       files=updated_files,
                       model=model,
                       chunk_size=chunk_size)

        logger.info(
            f"Finished INCREMENTAL indexing: +{len(new_files)} new, ~{len(modified_files)} modified, -{len(deleted_files)} deleted")

    except Exception as e:
        logger.error(f"Incremental indexing failed for session {session_id}: {e}", exc_info=True)
        _update_status(session_id, 'Error', 100, str(e), model=model, chunk_size=chunk_size)


def semantic_search(session_id: str, project_root: str, query: str, top_k: int = 10,
                    file_type_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Performs a semantic search with a tiered, keyword-driven ranking algorithm to ensure
    the most contextually relevant files are prioritized.
    """
    normalized_project_root = normalize_project_root(project_root)
    project_id = _project_root_to_id(normalized_project_root)

    status = get_status(session_id)
    if not status:
        raise ValueError("Session has not been indexed yet.")

    model_name = status.get('model', 'all-MiniLM-L6-v2')
    collection = get_chroma_client(session_id).get_collection(name=project_id)
    embedding_model = get_model(model_name)

    augmented_query = f"search query for code: {query}"
    query_embedding = embedding_model.encode(augmented_query).tolist()

    # Build where clause with $and operator for ChromaDB
    where_conditions = [
        {"project_id": project_id},
        {"session_id": session_id}
    ]
    if file_type_filter:
        where_conditions.append({"file_type": file_type_filter})
    
    where_clause = {"$and": where_conditions} if len(where_conditions) > 1 else where_conditions[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k * 10, 200), # Get a very large pool for the tiered ranking
        where=where_clause
    )

    if not results or not results.get('ids') or not results['ids'][0]:
        return []

    # --- Tiered Ranking Logic ---
    query_tokens = set(tokenize_identifier(query))
    key_context_tokens = {
        t for t in query_tokens if t in {
            'git', 'branch', 'commit', 'merge', 'diff', 'status', 'log', 'route', 'service', 'api',
            'component', 'modal', 'view', 'page', 'style', 'css', 'html', 'user', 'auth', 'test',
            'provider', 'config', 'session', 'preset', 'history', 'message', 'chat', 'file'
        }
    }
    if not key_context_tokens:
        common_verbs = {'add', 'get', 'set', 'update', 'delete', 'remove', 'change', 'switch', 'show', 'hide', 'run', 'create'}
        key_context_tokens = {t for t in query_tokens if t not in common_verbs}

    file_scores = defaultdict(lambda: {
        'total_score': 0, 'best_chunk_score': 0, 'best_chunk_doc': '',
        'chunk_count': 0, 'chunks': [], 'matched_keys': set()
    })

    for i, (distance, metadata, document) in enumerate(zip(results['distances'][0], results['metadatas'][0], results['documents'][0])):
        path = metadata['source']
        filename_tokens = set(tokenize_identifier(os.path.basename(path)))
        
        base_score = (1 - distance) * (1 / (1 + 0.1 * i)) # Increase decay

        # --- Tier 1: Direct Keyword Matches in Filename ---
        matched_keys = key_context_tokens.intersection(filename_tokens)
        num_matched_keys = len(matched_keys)

        if num_matched_keys > 0:
            # Apply a powerful multiplier for each keyword matched in the filename.
            final_score = base_score * (3 ** num_matched_keys)
            file_scores[path]['matched_keys'].update(matched_keys)
        else:
            # --- Tier 3: No Filename Match (Penalty) ---
            final_score = base_score * 0.1 # Drastically reduce score

        # --- Tier 2: Content-Based Bonus (less important) ---
        if any(key in document.lower() for key in key_context_tokens):
            final_score += 0.05

        file_scores[path]['total_score'] += final_score
        file_scores[path]['chunk_count'] += 1
        file_scores[path]['chunks'].append({'score': final_score, 'document': document})

        if final_score > file_scores[path]['best_chunk_score']:
            file_scores[path]['best_chunk_score'] = final_score
            file_scores[path]['best_chunk_doc'] = document

    # --- Final Aggregation and Sorting ---
    final_suggestions = []
    for path, data in file_scores.items():
        avg_score = data['total_score'] / data['chunk_count']
        final_score = avg_score * 0.6 + data['best_chunk_score'] * 0.4

        final_suggestions.append({
            'path': path,
            'score': final_score,
            'document': data['best_chunk_doc'],
            'chunk_count': data['chunk_count'],
            'matched_keys': list(data['matched_keys'])
        })

    final_suggestions.sort(key=lambda x: x['score'], reverse=True)
    return final_suggestions[:top_k]


def get_file_suggestions(session_id: str, project_root: str, partial_path: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get file suggestions based on partial path or filename."""
    normalized_project_root = normalize_project_root(project_root)
    status = get_status(session_id)
    if not status or status.get('status') != 'Indexed':
        return []

    indexed_files = status.get('files', {})
    if not indexed_files:
        return []

    partial_lower = partial_path.lower()
    suggestions = []

    for file_path in indexed_files.keys():
        filename = os.path.basename(file_path)
        path_lower = file_path.lower()

        # Calculate relevance score
        score = 0

        # Exact filename match
        if filename.lower() == partial_lower:
            score += 100
        # Filename starts with query
        elif filename.lower().startswith(partial_lower):
            score += 80
        # Filename contains query
        elif partial_lower in filename.lower():
            score += 60
        # Path contains query
        elif partial_lower in path_lower:
            score += 40
        # Fuzzy match on path components
        else:
            path_parts = Path(file_path).parts
            for part in path_parts:
                if partial_lower in part.lower():
                    score += 20
                    break

        if score > 0:
            suggestions.append({
                'path': file_path,
                'filename': filename,
                'score': score,
                'file_type': Path(file_path).suffix
            })

    suggestions.sort(key=lambda x: x['score'], reverse=True)
    return suggestions[:limit]


def is_index_stale(session_id: str, project_root: str) -> bool:
    """Check if the index for a session is stale."""
    normalized_project_root = normalize_project_root(project_root)
    status = get_status(session_id)
    if not status or status.get('status') != 'Indexed':
        return False

    indexed_files = status.get('files', {})
    if not indexed_files:
        return True

    for file_path, last_mtime in indexed_files.items():
        if not os.path.exists(file_path) or os.path.getmtime(file_path) > last_mtime:
            return True

    return False


def clean_index(session_id: str, project_root: str):
    """Deletes all indexing data for a session."""
    normalized_project_root = normalize_project_root(project_root)
    logger.info(f"Cleaning index for session: {session_id}, project: {project_root}")

    user_storage = UserStorageService()
    db_path = str(user_storage.get_embedding_path(session_id))

    try:
        client = get_chroma_client(session_id)
        client.reset()
        logger.info(f"Successfully reset ChromaDB for session '{session_id}'.")
        del client
    except Exception as e:
        logger.error(f"Failed to reset ChromaDB: {e}", exc_info=True)

    if os.path.exists(db_path):
        try:
            shutil.rmtree(db_path)
            logger.info(f"Successfully deleted ChromaDB directory '{db_path}'.")
        except OSError as e:
            logger.error(
                f"Error deleting ChromaDB directory {db_path}: {e}. The database was reset, but the folder could not be removed.")

    status_file = _get_status_file_path(session_id)
    if os.path.exists(status_file):
        os.remove(status_file)
        logger.info(f"Successfully deleted status file '{status_file}'.")

    if session_id in indexing_status:
        del indexing_status[session_id]
        logger.info(f"Successfully cleared in-memory status for '{session_id}'.")


# Private Helper Functions

def _update_status(session_id: str, status: str, progress: float, message: str,
                   last_indexed: Optional[float] = None,
                   files: Optional[Dict[str, float]] = None,
                   model: Optional[str] = None,
                   chunk_size: Optional[int] = None,
                   chunking_stats: Optional[Dict[str, int]] = None):
    """Helper to update the in-memory status dictionary."""
    if session_id not in indexing_status:
        indexing_status[session_id] = {}

    if status == 'Indexing' and progress == 0:
        indexing_status[session_id]['should_stop'] = False

    indexing_status[session_id]['status'] = status
    indexing_status[session_id]['progress'] = progress
    indexing_status[session_id]['message'] = message
    if last_indexed:
        indexing_status[session_id]['last_indexed'] = last_indexed
    if files is not None:
        indexing_status[session_id]['files'] = files
    if model:
        indexing_status[session_id]['model'] = model
    if chunk_size:
        indexing_status[session_id]['chunk_size'] = chunk_size
    if chunking_stats:
        indexing_status[session_id]['chunking_stats'] = chunking_stats

    _save_status(session_id)


def _project_root_to_id(project_root: str) -> str:
    """Creates a safe, filesystem-friendly ID from a project root path."""
    return ''.join(c for c in project_root if c.isalnum()).lower()

def normalize_project_root(project_root: str) -> str:
    """Normalizes the project root path."""
    return os.path.abspath(project_root).replace('\\', '/')

def tokenize_identifier(identifier: str) -> List[str]:
    """
    Intelligently tokenize an identifier regardless of its casing convention
    (camelCase, PascalCase, snake_case, kebab-case).
    """
    if not identifier:
        return []
    
    # Handle snake_case and kebab-case
    if '_' in identifier or '-' in identifier:
        return re.split('[_\-]', identifier.lower())

    # Handle camelCase and PascalCase
    tokens = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)|\d+', identifier)
    return [token.lower() for token in tokens if token]


def _get_files_to_index(project_root: str, embedding_ignore_patterns: List[str] = None) -> List[str]:
    """Scans the project directory and returns a list of files to be indexed.
    
    Args:
        project_root: The root directory of the project
        embedding_ignore_patterns: List of patterns to ignore (from session settings)
    """
    ignore_patterns = embedding_ignore_patterns or []

    excluded_files = {'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml'}
    included_extensions = {'.py', '.js', '.vue', '.ts', '.tsx', '.jsx', '.java', '.go', '.c', '.cpp', '.h', '.md',
                           '.html', '.css', '.scss', '.json'}

    all_files = []
    for root, dirs, files in os.walk(project_root):
        dirs[:] = [d for d in dirs if d not in ['.git', 'node_modules', '__pycache__', 'dist', 'build', '.next']]
        for file in files:
            # Normalize path separators to forward slashes immediately
            full_path = os.path.join(root, file)
            posix_path = Path(full_path).as_posix()
            all_files.append(posix_path)

    filtered_files = []
    for file_path in all_files:
        if any(fnmatch.fnmatch(file_path, pattern) for pattern in ignore_patterns):
            continue

        if Path(file_path).name in excluded_files:
            continue

        if Path(file_path).suffix in included_extensions:
            filtered_files.append(file_path)

    return filtered_files