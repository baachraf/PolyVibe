// --- api.js ---
const API_BASE_URL = "http://127.0.0.1:8001";

export async function getProjectConfig(projectRoot) {
    console.log("DEBUG: getProjectConfig called for projectRoot:", projectRoot);
    try {
        const response = await fetchApi(`/project/config?project_root=${encodeURIComponent(projectRoot)}`, { method: 'GET' });
        return response || {};
    } catch (error) {
        console.warn("Could not read project config:", error.message);
        return {};
    }
}

export async function getEnhancementConfig() {
    console.log("DEBUG: getEnhancementConfig called");
    try {
        const response = await fetchApi('/enhancement/config', { method: 'GET' });
        return response || {};
    } catch (error) {
        console.error("Failed to fetch enhancement config:", error);
        return {};
    }
}

export async function saveEnhancementConfig(provider, model) {
    console.log("DEBUG: saveEnhancementConfig called with provider:", provider, "model:", model);
    return fetchApi('/enhancement/config', {
        method: 'POST',
        body: JSON.stringify({ provider, model })
    });
}

export async function suggestContext(data) {
    console.log("DEBUG: suggestContext called with:", data);
    return fetchApi("/suggest-context", {
        method: 'POST',
        body: JSON.stringify(data),
    });
}

export async function fetchApi(endpoint, options = {}) {
    const separator = endpoint.includes('?') ? '&' : '?';
    const url = `${API_BASE_URL}${endpoint}${separator}t=${Date.now()}`;

    const fetchOptions = {
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...options.headers,
        },
    };

    try {
        const response = await fetch(url, fetchOptions);
        console.log(`DEBUG: Successful API response from ${endpoint}.`);
        if (!response.ok) {
            const errorBody = await response.json();
            console.error(`DEBUG: API call to ${endpoint} failed with status ${response.status}`, errorBody);
            throw new Error(errorBody.detail || `HTTP error! status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error(`DEBUG: Catch block in fetchApi for ${endpoint}: `, error);
        throw error;
    }
}

// --- API Key Management ---
export function getApiKeyStatus() {
    console.log("DEBUG: getApiKeyStatus called.");
    return fetchApi("/keys/status", { method: 'GET' });
}

export function updateApiKey(provider, apiKey) {
    console.log(`DEBUG: updateApiKey called for provider: ${provider}`);
    return fetchApi("/keys/update", {
        method: 'POST',
        body: JSON.stringify({ provider: provider, api_key: apiKey }),
    });
}

// --- LLM Provider and Model Endpoints ---
export function getAppConfig() {
    console.log("DEBUG: getAppConfig called.");
    return fetchApi("/app_config", { method: 'GET' });
}

export function getModelsForProvider(provider) {
    console.log(`DEBUG: getModelsForProvider called for: ${provider}`);
    return fetchApi(`/list_models?provider=${provider}`, { method: 'GET' });
}

export async function generateReply({ provider, model_name, history, system_prompt, generationConfig, projectRoot, historyTokenLimit, contextFilePaths = [], signal, onChunk, onDone, onError }) {
  console.log("DEBUG: generateReply called.", { provider, model_name, generationConfig, projectRoot, historyTokenLimit, contextFilePaths });
  try {
    const response = await fetch(`${API_BASE_URL}/generate_reply`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream'
      },
      body: JSON.stringify({ provider, model_name, history, system_prompt, generation_config: generationConfig, project_root: projectRoot, history_token_limit: historyTokenLimit, context_file_paths: contextFilePaths }),
      signal,
    });
    console.log("DEBUG: generateReply request body:", { provider, model_name, history, system_prompt, generation_config: generationConfig, project_root: projectRoot, history_token_limit: historyTokenLimit, context_file_paths: contextFilePaths });

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: `HTTP error! Status: ${response.status}` }));
        let errorMessage = errorData.detail || `HTTP error! Status: ${response.status}`;
        if (typeof errorMessage !== 'string') errorMessage = JSON.stringify(errorMessage);
        console.error("DEBUG: generateReply fetch failed with non-ok response:", errorMessage);
        throw new Error(errorMessage);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    console.log("DEBUG: Starting to read from generateReply stream.");

    while (true) {
        const { done, value } = await reader.read();
        if (done) {
            console.log("DEBUG: Stream finished (done is true).");
            if (onDone) onDone();
            break;
        }

        const chunkText = decoder.decode(value);
        buffer += chunkText;

        const events = buffer.split('\n\n');
        buffer = events.pop() || '';

        for (const event of events) {
            if (!event.trim()) continue;

            const lines = event.split('\n');
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const jsonString = line.substring(6);
                    if (jsonString.trim()) {
                        try {
                            const parsed = JSON.parse(jsonString);

                            if (parsed.type === 'reasoning' && parsed.content) {
                                if (onChunk) onChunk(parsed.content, 'reasoning');
                            } else if (parsed.type === 'answer' && parsed.content) {
                                if (onChunk) onChunk(parsed.content, 'answer');
                            } else if (parsed.type === 'phase_transition') {
                                console.log("DEBUG: Transitioned from reasoning to answer phase");
                            } else if (parsed.type === 'completion') {
                                console.log("DEBUG: Stream completion received");
                            } else if (parsed.text) {
                                if (onChunk) onChunk(parsed.text, 'answer');
                            } else if (parsed.error) {
                                console.error("DEBUG: Received error object from stream:", parsed.error);
                                const err = new Error(parsed.error);
                                if (onError) onError(err);
                                return;
                            } else if (parsed.complete) {
                                console.log("DEBUG: Legacy completion signal received");
                            }
                        } catch (e) {
                            console.error("DEBUG: Failed to parse stream chunk JSON:", jsonString.substring(0, 200), e);
                            const textMatch = jsonString.match(/"text":\s*"([^"]*)"/);
                            const reasoningMatch = jsonString.match(/"reasoning":\s*"([^"]*)"/);
                            const contentMatch = jsonString.match(/"content":\s*"([^"]*)"/);

                            if (textMatch && textMatch[1] && onChunk) {
                                onChunk(textMatch[1], 'answer');
                            } else if (reasoningMatch && reasoningMatch[1] && onChunk) {
                                onChunk(reasoningMatch[1], 'reasoning');
                            } else if (contentMatch && contentMatch[1] && onChunk) {
                                onChunk(contentMatch[1], 'answer');
                            }
                        }
                    }
                }
            }
        }
    }
  } catch (error) {
    if (error.name !== 'AbortError') {
        console.error(`DEBUG: API call to /generate_reply failed in catch block:`, error);
        if (onError) onError(error);
    } else {
        console.log("DEBUG: generateReply call was aborted by client.");
        if (onDone) onDone();
    }
  }
}

export function countTokens(provider, model_name, history, system_prompt, projectRoot, contextFilePaths = []) {
    const payload = { provider, model_name, history, system_prompt, project_root: projectRoot, context_file_paths: contextFilePaths };
    console.log("DEBUG: Sending /count_tokens request with payload:", {
      provider: payload.provider,
      model_name: payload.model_name,
      history_length: payload.history.length,
      context_files_count: payload.context_file_paths.length,
      project_root: payload.project_root,
    });
    return fetchApi("/count_tokens", {
        method: 'POST',
        body: JSON.stringify(payload)
    });
}

// --- Project Config Endpoints ---
export async function getConfig(projectRoot) {
  console.log("DEBUG: getConfig called for projectRoot:", projectRoot);
  const response = await fetch(`${API_BASE_URL}/config`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_root: projectRoot }),
  });
  if (!response.ok) throw new Error('Failed to fetch config');
  return response.json();
}

export async function updateConfig(projectRoot, ignoredPatterns) {
  console.log("DEBUG: updateConfig called for projectRoot:", projectRoot, { ignoredPatterns });
  const response = await fetch(`${API_BASE_URL}/config/update`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_root: projectRoot,
      config: {
        ignored_patterns: ignoredPatterns,
      },
    }),
  });
  if (!response.ok) throw new Error('Failed to update config');
  return response.json();
}

export async function getIgnoreFile(projectRoot) {
  console.log("DEBUG: getIgnoreFile called, which chains into getConfig.");
  const config = await getConfig(projectRoot);
  const patterns = config.ignored_patterns || [];
  return { content: patterns.join('\n') };
}

export async function saveIgnoreFile(projectRoot, content) {
    console.log("DEBUG: saveIgnoreFile called, which chains into updateConfig.");
  const patterns = content.split('\n').map(p => p.trim()).filter(p => p);
  return updateConfig(projectRoot, patterns);
}

// --- File System Endpoints ---
export function listDirectory(path, projectRoot, ignorePatterns = []) { 
    return fetchApi("/list_directory", { 
        method: 'POST', 
        body: JSON.stringify({ 
            path, 
            project_root: projectRoot,
            ignore_patterns: ignorePatterns 
        }) 
    }); 
}
export function readFile(path, projectRoot) { return fetchApi("/read_file", { method: 'POST', body: JSON.stringify({ path, project_root: projectRoot }) }); }

export function writeFile(path, content, projectRoot) {
    console.log("🚨 API DEBUG: writeFile called with:");
    console.log("🚨 API DEBUG: path:", path);
    console.log("🚨 API DEBUG: content:", content);
    console.log("🚨 API DEBUG: content length:", content?.length);
    console.log("🚨 API DEBUG: projectRoot:", projectRoot);

    return fetchApi("/write_file", {
        method: 'POST',
        body: JSON.stringify({ path, content, project_root: projectRoot })
    });
}

export function preflightUpdate(path, content, projectRoot) { return fetchApi("/preflight_update", { method: 'POST', body: JSON.stringify({ path, content, project_root: projectRoot }) }); }
export function validateFiles(paths, projectRoot) { return fetchApi("/validate_files", { method: 'POST', body: JSON.stringify({ paths, project_root: projectRoot }) }); }

export function safeWriteFile(path, content, projectRoot) {
    return fetchApi("/safe_write_file", {
        method: 'POST',
        body: JSON.stringify({ path, content, project_root: projectRoot })
    });
}

export function getFileDiff(path, newContent, projectRoot) {
    return fetchApi("/file_diff", {
        method: 'POST',
        body: JSON.stringify({
            path,
            new_content: newContent,
            project_root: projectRoot
        })
    });
}

export function deleteToRecycleBin(paths, projectRoot) {
    return fetchApi("/file/delete", {
        method: 'POST',
        body: JSON.stringify({
            paths,
            project_root: projectRoot
        })
    });
}

export function checkProjectInitialized(projectRoot) {
    return fetchApi(`/project/initialized?project_root=${encodeURIComponent(projectRoot)}`);
}

export function loadProjectState(projectRoot) {
    return fetchApi(`/project/load?project_root=${encodeURIComponent(projectRoot)}`);
}

export function saveProjectState(projectRoot, state) {
    return fetchApi("/project/save", {
        method: 'POST',
        body: JSON.stringify({
            project_root: projectRoot,
            state: state,
        }),
    });
}

// --- Structured Refactoring Endpoint ---
export function applyStructuredRefactor(projectRoot, plan) {
    console.log("DEBUG: applyStructuredRefactor called.");
    return fetchApi("/apply_structured_refactor", {
        method: 'POST',
        body: JSON.stringify({
            project_root: projectRoot,
            plan: plan,
        }),
    });
}

// --- Git Version Control Endpoints ---
export function gitCreateCommit(projectRoot, message, allowEmpty = false) {
    console.log("DEBUG: gitCreateCommit called:", { message, allowEmpty });
    return fetchApi("/git/commit", {
        method: 'POST',
        body: JSON.stringify({
            project_root: projectRoot,
            message: message,
            allow_empty: allowEmpty
        })
    });
}

export function gitIsRepo(projectRoot) {
    return fetchApi(`/git/is_repo?project_root=${encodeURIComponent(projectRoot)}`);
}

export function gitStatus(projectRoot) {
    return fetchApi(`/git/status?project_root=${encodeURIComponent(projectRoot)}`);
}

export function gitLog(projectRoot) {
    return fetchApi(`/git/log?project_root=${encodeURIComponent(projectRoot)}`);
}

export function gitDiff(projectRoot, filePath, staged = false) {
    const params = new URLSearchParams({
        project_root: projectRoot
    });
    if (filePath) {
        params.append('file_path', filePath);
    }
    if (staged) {
        params.append('staged', 'true');
    }
    return fetchApi(`/git/diff?${params.toString()}`);
}

export function gitStageFiles(projectRoot, filePaths) {
    console.log("DEBUG: gitStageFiles called for files:", filePaths);
    return fetchApi(`/git/stage?project_root=${encodeURIComponent(projectRoot)}`, {
        method: 'POST',
        body: JSON.stringify(filePaths),
    });
}

export function gitUnstageFiles(projectRoot, filePaths) {
    console.log("DEBUG: gitUnstageFiles called for files:", filePaths);
    return fetchApi(`/git/unstage?project_root=${encodeURIComponent(projectRoot)}`, {
        method: 'POST',
        body: JSON.stringify(filePaths),
    });
}

export function gitGetBranches(projectRoot) {
    console.log("DEBUG: gitGetBranches called");
    return fetchApi(`/git/branches?project_root=${encodeURIComponent(projectRoot)}`);
}

export function gitSwitchBranch(projectRoot, branchName, createNew = false) {
    console.log("DEBUG: gitSwitchBranch called:", { branchName, createNew });
    return fetchApi("/git/switch-branch", {
        method: 'POST',
        body: JSON.stringify({
            project_root: projectRoot,
            branch_name: branchName,
            create_new: createNew
        }),
    });
}

export function gitGetFileContent(projectRoot, filePath, revision = "HEAD") {
    console.log("DEBUG: gitGetFileContent called:", { filePath, revision });
    return fetchApi(`/git/file-content?project_root=${encodeURIComponent(projectRoot)}&file_path=${encodeURIComponent(filePath)}&revision=${encodeURIComponent(revision)}`);
}

export function enhancePrompt({ provider, model_name, prompt, enhancement_level, projectRoot }) {
    console.log("DEBUG: enhancePrompt called with level:", enhancement_level, "and projectRoot:", projectRoot);
    return fetchApi("/enhance_prompt", {
        method: 'POST',
        body: JSON.stringify({
            provider,
            model_name,
            prompt,
            enhancement_level,
            project_root: projectRoot,
        }),
    });
}

export function gitInitRepo(projectRoot) {
    console.log("DEBUG: gitInitRepo called");
    return fetchApi(`/git/init?project_root=${encodeURIComponent(projectRoot)}`, {
        method: 'POST'
    });
}

export function gitDeleteBranch(projectRoot, branchName, force = false) {
    console.log("DEBUG: gitDeleteBranch called:", { branchName, force });
    return fetchApi(`/git/delete-branch?project_root=${encodeURIComponent(projectRoot)}&branch_name=${encodeURIComponent(branchName)}&force=${force}`, {
        method: 'POST'
    });
}

export function gitFetchRemote(projectRoot, remote = "origin") {
    console.log("DEBUG: gitFetchRemote called:", { remote });
    return fetchApi("/git/fetch", {
        method: 'POST',
        body: JSON.stringify({
            project_root: projectRoot,
            remote: remote
        })
    });
}

export function gitPush(projectRoot, remote = "origin", branch = null) {
    console.log("DEBUG: gitPush called:", { remote, branch });
    const params = new URLSearchParams({
        project_root: projectRoot,
        remote: remote
    });
    if (branch) {
        params.append('branch', branch);
    }
    return fetchApi(`/git/push?${params.toString()}`, {
        method: 'POST'
    });
}

export function gitCheckoutCommit(projectRoot, commitHash) {
    console.log("DEBUG: gitCheckoutCommit called:", { commitHash });
    return fetchApi(`/git/checkout-commit?project_root=${encodeURIComponent(projectRoot)}&commit_hash=${encodeURIComponent(commitHash)}`, {
        method: 'POST'
    });
}

export function gitGetCommitDiff(projectRoot, commitHash) {
    console.log("DEBUG: gitGetCommitDiff called:", { commitHash });
    return fetchApi(`/git/commit-diff?project_root=${encodeURIComponent(projectRoot)}&commit_hash=${encodeURIComponent(commitHash)}`);
}

export function getDeepSeekBalance() {
    console.log("DEBUG: getDeepSeekBalance called");
    return fetchApi("/deepseek/balance", { method: 'GET' });
}

// --- Embedding API Endpoints ---
export function getEmbeddingModels() {
    console.log("DEBUG: getEmbeddingModels called");
    return fetchApi(`/api/embeddings/models`, { method: 'GET' });
}

export function isIndexStale(sessionId, projectRoot) {
    console.log("DEBUG: isIndexStale called for sessionId:", sessionId, "projectRoot:", projectRoot);
    return fetchApi(`/api/embeddings/stale?session_id=${encodeURIComponent(sessionId)}&project_root=${encodeURIComponent(projectRoot)}`, { method: 'GET' });
}

export function startIndexing(sessionId, projectRoot, model, chunkSize, incremental = true, embeddingIgnorePatterns = []) {
    console.log("DEBUG: startIndexing called for sessionId:", sessionId, "projectRoot:", projectRoot, "model:", model, "chunkSize:", chunkSize, "incremental:", incremental, "embeddingIgnorePatterns:", embeddingIgnorePatterns);
    return fetchApi("/api/embeddings/index", {
        method: 'POST',
        body: JSON.stringify({ 
            session_id: sessionId,
            project_root: projectRoot, 
            model: model, 
            chunk_size: chunkSize,
            incremental: incremental,
            embedding_ignore_patterns: embeddingIgnorePatterns
        }),
    });
}

export function getIndexingStatus(sessionId) {
    console.log("DEBUG: getIndexingStatus called for sessionId:", sessionId);
    return fetchApi(`/api/embeddings/status?session_id=${encodeURIComponent(sessionId)}`, { method: 'GET' });
}

export function stopIndexing(sessionId) {
    console.log("DEBUG: stopIndexing called for sessionId:", sessionId);
    return fetchApi("/api/embeddings/stop_indexing", {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId }),
    });
}

export function cleanIndex(sessionId, projectRoot) {
    console.log("DEBUG: cleanIndex called for sessionId:", sessionId, "projectRoot:", projectRoot);
    return fetchApi("/api/embeddings/clean_index", {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, project_root: projectRoot }),
    });
}

export async function getContextSuggestions({ sessionId, query, projectRoot }) {
    console.log("DEBUG: getContextSuggestions called with sessionId:", sessionId, "query:", query, "projectRoot:", projectRoot);
    const result = await fetchApi("/suggestions", {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, query: query, project_root: projectRoot }),
    });
    return result;
}

// --- New API Functions for Centralized Storage ---

// General settings
export async function getGeneralSettings() {
    console.log("DEBUG: getGeneralSettings called");
    return fetchApi("/project/user/settings", { method: 'GET' });
}

export async function saveGeneralSettings(settings) {
    console.log("DEBUG: saveGeneralSettings called with:", settings);
    return fetchApi("/project/user/settings", {
        method: 'POST',
        body: JSON.stringify(settings),
    });
}

// API Keys
export async function getApiKeys() {
    console.log("DEBUG: getApiKeys called");
    return fetchApi("/project/user/api-keys", { method: 'GET' });
}

export async function saveApiKeys(apiKeys) {
    console.log("DEBUG: saveApiKeys called with:", apiKeys);
    return fetchApi("/project/user/api-keys", {
        method: 'POST',
        body: JSON.stringify(apiKeys),
    });
}

// Global presets
export async function getGlobalPresets() {
    console.log("DEBUG: getGlobalPresets called");
    return fetchApi("/project/user/presets", { method: 'GET' });
}

export async function saveGlobalPresets(presets) {
    console.log("DEBUG: saveGlobalPresets called with:", presets);
    return fetchApi("/project/user/presets", {
        method: 'POST',
        body: JSON.stringify(presets),
    });
}

// Session management
export async function getSessions() {
    console.log("DEBUG: getSessions called");
    return fetchApi("/project/session/list", { method: 'GET' });
}

export async function createSession(sessionData) {
    console.log("DEBUG: createSession called with:", sessionData);
    return fetchApi("/project/session/create", {
        method: 'POST',
        body: JSON.stringify(sessionData),
    });
}

export async function loadSession(sessionId) {
    console.log("DEBUG: loadSession called for sessionId:", sessionId);
    return fetchApi(`/project/session/load?session_id=${sessionId}`, { method: 'GET' });
}

export async function loadAllSessions() {
    console.log("DEBUG: loadAllSessions called");
    return fetchApi("/project/session/load-all", { method: 'GET' });
}

export async function saveSession(sessionId, state) {
    console.log("DEBUG: saveSession called for sessionId:", sessionId);
    // Backend expects session_id as query param and state as body
    return fetchApi(`/project/session/save?session_id=${sessionId}`, {
        method: 'POST',
        body: JSON.stringify(state),
    });
}

export async function deleteSession(sessionId) {
    console.log("DEBUG: deleteSession called for sessionId:", sessionId);
    return fetchApi(`/project/session/delete?session_id=${sessionId}`, {
        method: 'POST',
    });
}

export async function getLastSession() {
    console.log("DEBUG: getLastSession called");
    return fetchApi("/project/session/last", { method: 'GET' });
}

// App startup
export async function appStartup() {
    console.log("DEBUG: appStartup called");
    return fetchApi("/project/app/startup", { method: 'GET' });
}