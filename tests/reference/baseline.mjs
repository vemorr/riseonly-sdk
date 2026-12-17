import { createServer } from 'http';
import { createHmac, timingSafeEqual } from 'crypto';

// src/bot.ts

// src/constants.ts
var DEFAULT_API_BASE = "https://api.riseonly.net";
var CANONICAL_API_PREFIX = "/api/bot/v1";
var WEBHOOK_SECRET_HEADER = "x-riseonly-bot-api-secret-token";
var IDEMPOTENCY_HEADER = "x-request-id";
var SUPPORTED_METHODS = [
  "getMe",
  "getStartLink",
  "sendMessage",
  "sendPhoto",
  "sendVideo",
  "sendDocument",
  "sendAudio",
  "sendVoice",
  "sendAnimation",
  "uploadMedia",
  "editMessageText",
  "deleteMessage",
  "sendChatAction",
  "getUpdates",
  "setWebhook",
  "deleteWebhook",
  "getWebhookInfo",
  "setMyCommands",
  "getMyCommands",
  "deleteMyCommands",
  "setMyName",
  "getMyName",
  "setMyDescription",
  "getMyDescription",
  "setMyProfilePhoto",
  "removeMyProfilePhoto",
  "answerCallbackQuery",
  "getChat"
];
var UPDATE_TYPES = [
  "message",
  "edited_message",
  "callback_query",
  "chat_member",
  "my_chat_member"
];
var CHAT_ACTIONS = [
  "typing",
  "upload_photo",
  "record_video",
  "upload_video",
  "record_voice",
  "upload_voice",
  "upload_document",
  "choose_sticker",
  "find_location",
  "record_video_note",
  "upload_video_note"
];
var COMMAND_SCOPES = [
  "default",
  "all_private_chats",
  "all_group_chats",
  "all_chat_administrators"
];
var CHAT_MEMBER_STATUSES = [
  "creator",
  "administrator",
  "member",
  "left",
  "kicked"
];

// src/errors.ts
var RiseonlyError = class _RiseonlyError extends Error {
  code;
  retryAfter;
  response;
  constructor(message, code, retryAfter, response) {
    super(message);
    this.name = "RiseonlyError";
    this.code = code;
    this.retryAfter = retryAfter;
    this.response = response;
  }
  static fromApiResponse(body) {
    return new _RiseonlyError(
      body.description,
      body.error_code,
      body.parameters?.retry_after,
      body
    );
  }
};
var RiseonlyNetworkError = class extends RiseonlyError {
  cause;
  constructor(message, cause, code = 0) {
    super(message, code);
    this.name = "RiseonlyNetworkError";
    this.cause = cause;
  }
};
var RiseonlyTimeoutError = class extends RiseonlyNetworkError {
  constructor(message = "Request timed out") {
    super(message, void 0, 408);
    this.name = "RiseonlyTimeoutError";
  }
};
var RiseonlyAbortError = class extends RiseonlyNetworkError {
  constructor(message = "Request was aborted", cause) {
    super(message, cause, 499);
    this.name = "RiseonlyAbortError";
  }
};
var RiseonlyResponseError = class extends RiseonlyNetworkError {
  status;
  body;
  constructor(message, status, body) {
    super(message, void 0, status);
    this.name = "RiseonlyResponseError";
    this.status = status;
    this.body = body;
  }
};
function getStartPayload(message) {
  return /^\/start(?:@[A-Za-z0-9_]+)?[ \t]+([A-Za-z0-9_-]{1,64})$/.exec(
    message.text?.trim() ?? ""
  )?.[1];
}
var COMMAND_RE = /^\/([A-Za-z0-9_]+)(?:@([A-Za-z0-9_]+))?(?:\s+([\s\S]*))?$/;
var GROUP_CHAT_TYPES = /* @__PURE__ */ new Set(["group", "supergroup", "channel"]);
function parseCommand(text) {
  const match = COMMAND_RE.exec(text?.trim() ?? "");
  if (!match) {
    return void 0;
  }
  return {
    command: match[1].toLowerCase(),
    target: match[2],
    args: match[3]?.trim() ?? ""
  };
}
function isGroupChat(chat) {
  return GROUP_CHAT_TYPES.has(chat?.type?.toLowerCase() ?? "");
}
function serializeCommandScope(scope) {
  if (scope === void 0) {
    return void 0;
  }
  if (typeof scope === "string") {
    return scope;
  }
  if (scope.type === "chat") {
    const chatId = scope.chat_id?.trim();
    if (!chatId) {
      throw new Error("chat_id is required for a chat command scope");
    }
    return `chat:${chatId}`;
  }
  return scope.type;
}
var INIT_DATA_HASH_RE = /^[0-9a-f]{64}$/;
function parseInitData(encoded) {
  const fields = Object.fromEntries(new URLSearchParams(encoded).entries());
  return fields;
}
function buildInitDataCheckString(fields) {
  return Object.entries(fields).filter(([key]) => key !== "hash").sort(([left], [right]) => left.localeCompare(right)).map(([key, value]) => `${key}=${value}`).join("\n");
}
function deriveInitDataSecret(botToken) {
  return createHmac("sha256", "WebAppData").update(botToken).digest();
}
function signInitData(botToken, dataCheckString) {
  const secret = deriveInitDataSecret(botToken);
  return createHmac("sha256", secret).update(dataCheckString).digest("hex");
}
function verifyInitData(botToken, encoded) {
  const fields = parseInitData(encoded);
  const hash = fields.hash;
  if (!hash) {
    throw new Error("init data hash is missing");
  }
  if (!INIT_DATA_HASH_RE.test(hash)) {
    throw new Error("init data signature is invalid");
  }
  const dataCheckString = buildInitDataCheckString(fields);
  const expected = signInitData(botToken, dataCheckString);
  const left = Buffer.from(hash, "hex");
  const right = Buffer.from(expected, "hex");
  if (left.length !== right.length || !timingSafeEqual(left, right)) {
    throw new Error("init data signature is invalid");
  }
  const authDate = Number(fields.auth_date);
  const expiresAt = Number(fields.expires_at);
  if (!Number.isSafeInteger(authDate) || !Number.isSafeInteger(expiresAt) || expiresAt <= authDate) {
    throw new Error("init data timestamps are invalid");
  }
  if (expiresAt < Date.now()) {
    throw new Error("init data has expired");
  }
  return fields;
}
function extractInitDataFromLaunchUrl(launchUrl) {
  const url = new URL(launchUrl);
  const hash = url.hash.startsWith("#") ? url.hash.slice(1) : url.hash;
  if (!hash) {
    return null;
  }
  return new URLSearchParams(hash).get("riseonlyInitData");
}
function createRequestId() {
  return crypto.randomUUID();
}

// src/client.ts
var ApiClient = class {
  token;
  baseUrl;
  fetchImpl;
  requestTimeoutMs;
  useCompatibleEndpoint;
  constructor(token, options = {}) {
    if (!token?.trim()) {
      throw new Error("bot token is required");
    }
    this.token = token.trim();
    this.baseUrl = (options.baseUrl ?? DEFAULT_API_BASE).replace(/\/$/, "");
    const fetchImpl = options.fetch ?? globalThis.fetch;
    if (typeof fetchImpl !== "function") {
      throw new Error("global fetch is unavailable; provide ClientOptions.fetch");
    }
    this.fetchImpl = options.fetch ? fetchImpl : fetchImpl.bind(globalThis);
    this.requestTimeoutMs = options.requestTimeoutMs ?? 6e4;
    if (!Number.isFinite(this.requestTimeoutMs) || this.requestTimeoutMs <= 0) {
      throw new Error("requestTimeoutMs must be a positive number");
    }
    this.useCompatibleEndpoint = options.useCompatibleEndpoint ?? false;
  }
  /**
   * Returns the platform capabilities document.
   */
  async getCapabilities(signal) {
    const url = `${this.baseUrl}${CANONICAL_API_PREFIX}/capabilities`;
    const { response, body } = await this.fetchJson(url, {
      method: "GET",
      headers: { Accept: "application/json" }
    }, { signal });
    if (!response.ok) {
      throw new RiseonlyResponseError(
        `capabilities request failed with status ${response.status}`,
        response.status,
        serializeResponseBody(body)
      );
    }
    if (!isRecord(body) || !Array.isArray(body.methods)) {
      throw new RiseonlyResponseError("capabilities response is invalid", response.status);
    }
    return body;
  }
  /**
   * Calls a Bot API method and returns the typed result.
   */
  async callMethod(method, payload = {}, options = {}) {
    const envelope = await this.request(method, payload, options);
    return envelope.result;
  }
  /**
   * Performs a raw Bot API request and returns the full envelope.
   */
  async request(method, payload = {}, options = {}) {
    const url = this.buildMethodUrl(method);
    const headers = {
      Authorization: `Bot ${this.token}`,
      Accept: "application/json",
      "Content-Type": "application/json"
    };
    if (options.requestId) {
      headers[IDEMPOTENCY_HEADER] = options.requestId;
    }
    const { response, body } = await this.fetchJson(
      url,
      {
        method: "POST",
        headers,
        body: JSON.stringify(payload)
      },
      options
    );
    if (isApiErrorResponse(body)) {
      throw RiseonlyError.fromApiResponse(body);
    }
    if (!response.ok) {
      throw new RiseonlyResponseError(
        `Bot API request failed with status ${response.status}`,
        response.status,
        serializeResponseBody(body)
      );
    }
    if (!isRecord(body) || body.ok !== true || !("result" in body)) {
      throw new RiseonlyResponseError("Bot API response envelope is invalid", response.status);
    }
    return body;
  }
  async getMe(options) {
    return this.callMethod("getMe", {}, options);
  }
  /** Returns this bot's public link, optionally carrying an opaque start parameter. */
  async getStartLink(startParam, options) {
    return this.callMethod(
      "getStartLink",
      startParam === void 0 ? {} : { start_param: startParam },
      options
    );
  }
  async sendMessage(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("sendMessage", payload, request);
  }
  async sendPhoto(photo, options) {
    return this.sendMedia("sendPhoto", "photo", photo, options);
  }
  async sendVideo(video, options) {
    return this.sendMedia("sendVideo", "video", video, options);
  }
  async sendDocument(document, options) {
    return this.sendMedia("sendDocument", "document", document, options);
  }
  async sendAudio(audio, options) {
    return this.sendMedia("sendAudio", "audio", audio, options);
  }
  async sendVoice(voice, options) {
    return this.sendMedia("sendVoice", "voice", voice, options);
  }
  async sendAnimation(animation, options) {
    return this.sendMedia("sendAnimation", "animation", animation, options);
  }
  async uploadMedia(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("uploadMedia", payload, request);
  }
  async editMessageText(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("editMessageText", payload, request);
  }
  async deleteMessage(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("deleteMessage", payload, request);
  }
  async sendChatAction(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("sendChatAction", payload, request);
  }
  async getUpdates(options = {}) {
    const { request, payload } = splitRequestOptions(options);
    const serverTimeoutMs = (options.timeout ?? 0) * 1e3 + 5e3;
    request.timeoutMs ??= Math.max(this.requestTimeoutMs, serverTimeoutMs);
    return this.callMethod("getUpdates", payload, request);
  }
  async setWebhook(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("setWebhook", payload, request);
  }
  async deleteWebhook(options = {}) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("deleteWebhook", payload, request);
  }
  async getWebhookInfo(options) {
    return this.callMethod("getWebhookInfo", {}, options);
  }
  async setMyCommands(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("setMyCommands", withWireScope(payload), request);
  }
  async getMyCommands(options = {}) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("getMyCommands", withWireScope(payload), request);
  }
  async deleteMyCommands(options = {}) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("deleteMyCommands", withWireScope(payload), request);
  }
  async setMyName(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("setMyName", payload, request);
  }
  async getMyName(options = {}) {
    return this.callMethod("getMyName", {}, options);
  }
  async setMyDescription(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("setMyDescription", payload, request);
  }
  async getMyDescription(options = {}) {
    return this.callMethod("getMyDescription", {}, options);
  }
  async setMyProfilePhoto(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("setMyProfilePhoto", payload, request);
  }
  async removeMyProfilePhoto(options = {}) {
    return this.callMethod("removeMyProfilePhoto", {}, options);
  }
  async answerCallbackQuery(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("answerCallbackQuery", payload, request);
  }
  async getChat(options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod("getChat", payload, request);
  }
  async sendMedia(method, field, media, options) {
    const { request, payload } = splitRequestOptions(options);
    return this.callMethod(
      method,
      {
        ...payload,
        [field]: this.normalizeMedia(media)
      },
      request
    );
  }
  normalizeMedia(media) {
    if (typeof media === "string") {
      return media;
    }
    if (media.file_id || media.url) {
      return Object.fromEntries(
        Object.entries(media).filter(
          (entry) => typeof entry[1] === "string" || typeof entry[1] === "number"
        )
      );
    }
    throw new Error("media requires file_id or url");
  }
  buildMethodUrl(method) {
    if (this.useCompatibleEndpoint) {
      return `${this.baseUrl}/bot${this.token}/${method}`;
    }
    return `${this.baseUrl}${CANONICAL_API_PREFIX}/${method}`;
  }
  async fetchJson(url, init, options = {}) {
    const controller = new AbortController();
    let timedOut = false;
    const timeoutMs = options.timeoutMs ?? this.requestTimeoutMs;
    if (!Number.isFinite(timeoutMs) || timeoutMs <= 0) {
      throw new Error("timeoutMs must be a positive number");
    }
    const abortFromCaller = () => controller.abort(options.signal?.reason);
    if (options.signal?.aborted) {
      throw new RiseonlyAbortError("Request was aborted", options.signal.reason);
    }
    options.signal?.addEventListener("abort", abortFromCaller, { once: true });
    const timeout = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, timeoutMs);
    let response;
    try {
      response = await this.fetchImpl(url, { ...init, signal: controller.signal });
    } catch (error) {
      if (controller.signal.aborted) {
        if (timedOut) {
          throw new RiseonlyTimeoutError();
        }
        throw new RiseonlyAbortError("Request was aborted", error);
      }
      throw new RiseonlyNetworkError("network request failed", error);
    } finally {
      clearTimeout(timeout);
      options.signal?.removeEventListener("abort", abortFromCaller);
    }
    let text;
    try {
      text = await response.text();
    } catch (error) {
      throw new RiseonlyNetworkError("unable to read response body", error, response.status);
    }
    if (!text) {
      throw new RiseonlyResponseError("Bot API returned an empty response", response.status);
    }
    try {
      return { response, body: JSON.parse(text) };
    } catch {
      throw new RiseonlyResponseError(
        "Bot API returned a non-JSON response",
        response.status,
        text.slice(0, 4096)
      );
    }
  }
};
function splitRequestOptions(options) {
  const { requestId, signal, timeoutMs, ...payload } = options;
  return {
    request: { requestId, signal, timeoutMs },
    payload
  };
}
function withWireScope(payload) {
  if (payload.scope === void 0) {
    return payload;
  }
  return {
    ...payload,
    scope: serializeCommandScope(payload.scope)
  };
}
function isRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function isApiErrorResponse(value) {
  return isRecord(value) && value.ok === false && typeof value.error_code === "number" && typeof value.description === "string";
}
function serializeResponseBody(body) {
  try {
    return JSON.stringify(body).slice(0, 4096);
  } catch {
    return void 0;
  }
}
function parseWebhookUpdate(body) {
  if (!body || typeof body !== "object") {
    throw new Error("webhook body must be an object");
  }
  const update = body;
  if (typeof update.update_id !== "number") {
    throw new Error("webhook body is missing update_id");
  }
  return update;
}
function verifyWebhookSecret(headers, secretToken) {
  if (!secretToken) {
    return true;
  }
  const headerEntry = Object.entries(headers).find(
    ([name]) => name.toLowerCase() === WEBHOOK_SECRET_HEADER
  );
  const headerValue = headerEntry?.[1];
  if (!headerValue) {
    return false;
  }
  const received = Array.isArray(headerValue) ? headerValue[0] : headerValue;
  if (typeof received !== "string") {
    return false;
  }
  const actual = Buffer.from(received);
  const expected = Buffer.from(secretToken);
  return actual.length === expected.length && timingSafeEqual(actual, expected);
}
function createWebhookHandler(options) {
  return async (request) => {
    if (!verifyWebhookSecret(request.headers, options.secretToken)) {
      return { status: 401, body: { ok: false, description: "invalid webhook secret" } };
    }
    let update;
    try {
      update = parseWebhookUpdate(request.body);
    } catch (error) {
      await notifyWebhookError(options.onError, error);
      return { status: 400, body: { ok: false, description: "invalid webhook payload" } };
    }
    try {
      await options.onUpdate(update);
      return { status: 200, body: { ok: true } };
    } catch (error) {
      await notifyWebhookError(options.onError, error);
      return { status: 500, body: { ok: false, description: "webhook handler failed" } };
    }
  };
}
async function notifyWebhookError(handler, error) {
  try {
    await handler?.(error);
  } catch {
    return;
  }
}

// src/bot.ts
var RiseonlyBot = class extends ApiClient {
  listeners = {
    message: [],
    edited_message: [],
    callback_query: [],
    my_chat_member: [],
    chat_member: [],
    update: [],
    polling_error: [],
    error: []
  };
  configuredUsername;
  botInfoTask;
  pollingOptions;
  webhookOptions;
  polling = false;
  pollingAbort;
  pollingTask;
  offset = 0;
  webhookServer;
  constructor(token, options = {}) {
    super(token, options);
    this.configuredUsername = options.username?.trim().replace(/^@/, "") || void 0;
    this.pollingOptions = normalizePollingOptions(options.polling);
    this.webhookOptions = options.webhook === false ? void 0 : options.webhook;
    if (options.allowed_updates) {
      this.pollingOptions.allowed_updates = options.allowed_updates;
    }
    if (this.pollingOptions.autoStart) {
      void this.startPolling();
    }
  }
  /**
   * Registers an event listener.
   */
  on(event, handler) {
    this.listeners[event].push(handler);
    return this;
  }
  /**
   * Removes a previously registered listener.
   */
  off(event, handler) {
    const bucket = this.listeners[event];
    const index = bucket.indexOf(handler);
    if (index >= 0) {
      bucket.splice(index, 1);
    }
    return this;
  }
  /**
   * Registers a one-time event listener.
   */
  once(event, handler) {
    const wrapper = ((...args) => {
      this.off(event, wrapper);
      return handler(...args);
    });
    return this.on(event, wrapper);
  }
  /**
   * Handles slash commands in private chats and groups. In a group, `/command@otherbot`
   * is addressed to another bot and skipped; `/command` and `/command@thisbot` run.
   */
  command(commands, handler) {
    const accepted = new Set(
      (Array.isArray(commands) ? commands : [commands]).map((command) => command.replace(/^\//, "").toLowerCase()).filter(Boolean)
    );
    return this.on("message", async (message, update) => {
      const parsed = parseCommand(message.text);
      if (!parsed || !accepted.has(parsed.command)) {
        return;
      }
      if (parsed.target !== void 0 && !await this.isOwnTag(parsed.target)) {
        return;
      }
      await handler(message, update);
    });
  }
  /**
   * Returns this bot's profile from `getMe()`, read once and cached.
   */
  async getBotInfo(refresh = false) {
    if (refresh || !this.botInfoTask) {
      const task = this.getMe();
      this.botInfoTask = task;
      task.catch(() => {
        if (this.botInfoTask === task) {
          this.botInfoTask = void 0;
        }
      });
    }
    return this.botInfoTask;
  }
  async isOwnTag(target) {
    const own = this.configuredUsername ?? (await this.getBotInfo()).username;
    return own !== void 0 && own.toLowerCase() === target.toLowerCase();
  }
  hears(trigger, handler) {
    return this.on("message", async (message, update) => {
      if (message.text === void 0) {
        return;
      }
      if (typeof trigger === "string") {
        if (message.text === trigger) {
          await handler(message, null, update);
        }
        return;
      }
      trigger.lastIndex = 0;
      const match = trigger.exec(message.text);
      if (match) {
        await handler(message, match, update);
      }
    });
  }
  action(trigger, handler) {
    return this.on("callback_query", async (query, update) => {
      if (query.data === void 0) {
        return;
      }
      const matches = typeof trigger === "string" ? query.data === trigger : testPattern(trigger, query.data);
      if (matches) {
        await handler(query, update);
      }
    });
  }
  catch(handler) {
    return this.on("error", handler);
  }
  async setup(options) {
    const commandSets = [
      ...options.commands ? [{
        commands: options.commands,
        scope: options.commandScope,
        languageCode: options.languageCode
      }] : [],
      ...options.commandSets ?? []
    ];
    assertDistinctCommandSets(commandSets);
    if (options.name !== void 0) {
      const current = await this.getMyName();
      if (current.name !== options.name) {
        await this.setMyName({ name: options.name });
      }
    }
    if (options.description !== void 0) {
      const current = await this.getMyDescription();
      if (current.description !== options.description) {
        await this.setMyDescription({ description: options.description });
      }
    }
    if (options.profilePhoto !== void 0) {
      const current = await this.getMe();
      const desiredUrl = typeof options.profilePhoto === "string" ? options.profilePhoto : options.profilePhoto.url;
      if (current.avatar_url !== desiredUrl) {
        await this.setMyProfilePhoto({ photo: options.profilePhoto });
      }
    }
    for (const set of commandSets) {
      const current = await this.getMyCommands({
        scope: set.scope,
        language_code: set.languageCode
      });
      if (!commandsEqual(current, set.commands)) {
        await this.setMyCommands({
          commands: set.commands,
          scope: set.scope,
          language_code: set.languageCode
        });
      }
    }
    if (options.webhook === false) {
      const current = await this.getWebhookInfo();
      if (current.url || current.enabled) {
        await this.deleteWebhook();
      }
    } else if (options.webhook) {
      await this.setWebhook(options.webhook);
    }
  }
  /**
   * Starts long polling for bot updates.
   */
  async startPolling(options = {}) {
    if (this.polling) {
      return;
    }
    const pollingOptions = normalizePollingOptions({
      ...this.pollingOptions,
      ...options,
      autoStart: true
    });
    this.polling = true;
    this.pollingOptions = pollingOptions;
    this.pollingAbort = new AbortController();
    this.pollingTask = this.pollLoop();
  }
  /**
   * Stops long polling.
   */
  async stopPolling() {
    this.polling = false;
    this.pollingAbort?.abort();
    await this.pollingTask;
    this.pollingAbort = void 0;
    this.pollingTask = void 0;
  }
  async launch(options = {}) {
    await this.startPolling(options);
  }
  async stop() {
    await Promise.all([this.stopPolling(), this.stopWebhook()]);
  }
  /**
   * Starts a built-in HTTP server that receives webhook updates.
   */
  async startWebhook(options = {}) {
    const config = { ...this.webhookOptions, ...options };
    this.webhookOptions = config;
    const path = config.path ?? "/";
    const host = config.host ?? "0.0.0.0";
    const port = config.port ?? 3e3;
    if (!path.startsWith("/")) {
      throw new Error("webhook path must start with /");
    }
    if (config.maxBodyBytes !== void 0 && config.maxBodyBytes <= 0) {
      throw new Error("maxBodyBytes must be positive");
    }
    const handler = createWebhookHandler({
      secretToken: config.secretToken,
      onUpdate: (update) => this.processUpdate(update),
      onError: (error) => this.emit("error", error)
    });
    if (this.webhookServer) {
      return;
    }
    this.webhookServer = createServer(async (req, res) => {
      if (req.method !== "POST" || req.url?.split("?")[0] !== path) {
        respond(res, 404, { ok: false });
        return;
      }
      try {
        const body = await readJsonBody(req, config.maxBodyBytes);
        const result = await handler({
          headers: normalizeHeaders(req.headers),
          body
        });
        respond(res, result.status, result.body);
      } catch (error) {
        await this.emitError(error);
        const status = error instanceof WebhookPayloadTooLargeError ? 413 : 500;
        respond(res, status, { ok: false });
      }
    });
    await new Promise((resolve, reject) => {
      this.webhookServer.once("error", reject);
      this.webhookServer.listen(port, host, () => resolve());
    });
  }
  /**
   * Stops the built-in webhook server.
   */
  async stopWebhook() {
    if (!this.webhookServer) {
      return;
    }
    const server = this.webhookServer;
    this.webhookServer = void 0;
    await new Promise((resolve, reject) => {
      server.close((error) => error ? reject(error) : resolve());
    });
  }
  /**
   * Processes a single update and dispatches events.
   */
  async processUpdate(update) {
    await this.emit("update", update);
    if (update.message) {
      await this.emit("message", update.message, update);
    }
    if (update.edited_message) {
      await this.emit("edited_message", update.edited_message, update);
    }
    if (update.callback_query) {
      await this.emit("callback_query", update.callback_query, update);
    }
    if (update.my_chat_member) {
      await this.emit("my_chat_member", update.my_chat_member, update);
    }
    if (update.chat_member) {
      await this.emit("chat_member", update.chat_member, update);
    }
  }
  /**
   * Replies to a message in its chat, and in its topic when the group has topics.
   */
  async reply(message, text, extra = {}) {
    return this.sendMessage({
      chat_id: message.chat.id,
      text,
      reply_to_message_id: message.message_id,
      ...message.message_thread_id ? { message_thread_id: message.message_thread_id } : {},
      ...extra
    });
  }
  /**
   * Answers a callback query and optionally sends a toast.
   */
  async answer(query, text, showAlert = false) {
    return this.answerCallbackQuery({
      callback_query_id: query.id,
      text,
      show_alert: showAlert
    });
  }
  async pollLoop() {
    let consecutiveFailures = 0;
    while (this.polling) {
      try {
        const updates = await this.getUpdates({
          offset: this.offset,
          timeout: this.pollingOptions.timeout,
          limit: this.pollingOptions.limit,
          allowed_updates: this.pollingOptions.allowed_updates,
          signal: this.pollingAbort?.signal
        });
        let processed = 0;
        for (const update of updates) {
          if (update.update_id < this.offset) {
            continue;
          }
          await this.processUpdate(update);
          this.offset = Math.max(this.offset, update.update_id + 1);
          processed += 1;
        }
        consecutiveFailures = 0;
        if (processed === 0) {
          await sleep(this.pollingOptions.interval ?? 1e3, this.pollingAbort?.signal);
        }
      } catch (error) {
        if (!this.polling || isAbortError(error)) {
          return;
        }
        try {
          await this.emit("polling_error", error);
        } catch {
        }
        const retryDelay = pollingRetryDelay(
          error,
          consecutiveFailures,
          this.pollingOptions
        );
        consecutiveFailures += 1;
        await sleep(retryDelay, this.pollingAbort?.signal);
      }
    }
  }
  async emit(event, ...args) {
    let firstError;
    for (const listener of [...this.listeners[event]]) {
      try {
        await listener(...args);
      } catch (error) {
        firstError ??= error;
        if (event !== "error") {
          await this.emitError(error);
        }
      }
    }
    if (firstError !== void 0) {
      throw firstError;
    }
  }
  async emitError(error) {
    for (const listener of [...this.listeners.error]) {
      try {
        await listener(error);
      } catch {
        continue;
      }
    }
  }
};
function commandsEqual(left, right) {
  return left.length === right.length && left.every(
    (command, index) => command.command === right[index]?.command && command.description === right[index]?.description
  );
}
function assertDistinctCommandSets(sets) {
  const seen = /* @__PURE__ */ new Set();
  for (const set of sets) {
    const scope = serializeCommandScope(set.scope) ?? "default";
    const language = set.languageCode?.trim().toLowerCase() ?? "";
    const key = `${scope}
${language}`;
    if (seen.has(key)) {
      throw new Error(
        `setup() got two command lists for scope "${scope}" and language "${language || "any"}"`
      );
    }
    seen.add(key);
  }
}
function normalizePollingOptions(value) {
  if (!value) {
    return {
      interval: 1e3,
      retryInitialInterval: 1e3,
      retryMaxInterval: 3e4,
      timeout: 30,
      limit: 100,
      autoStart: false
    };
  }
  if (value === true) {
    return {
      interval: 1e3,
      retryInitialInterval: 1e3,
      retryMaxInterval: 3e4,
      timeout: 30,
      limit: 100,
      autoStart: true
    };
  }
  const normalized = {
    interval: 1e3,
    retryInitialInterval: 1e3,
    retryMaxInterval: 3e4,
    timeout: 30,
    limit: 100,
    autoStart: true,
    ...value
  };
  validatePollingRetryOptions(normalized);
  return normalized;
}
function validatePollingRetryOptions(options) {
  const initial = options.retryInitialInterval ?? 1e3;
  const maximum = options.retryMaxInterval ?? 3e4;
  if (!Number.isFinite(initial) || initial <= 0) {
    throw new Error("retryInitialInterval must be a positive number");
  }
  if (!Number.isFinite(maximum) || maximum < initial) {
    throw new Error("retryMaxInterval must be greater than or equal to retryInitialInterval");
  }
}
function pollingRetryDelay(error, consecutiveFailures, options) {
  if (error instanceof RiseonlyError && error.retryAfter !== void 0) {
    return Math.max(0, error.retryAfter * 1e3);
  }
  const initial = options.retryInitialInterval ?? 1e3;
  const maximum = options.retryMaxInterval ?? 3e4;
  const exponent = Math.min(consecutiveFailures, 30);
  const ceiling = Math.min(maximum, initial * 2 ** exponent);
  return Math.floor(Math.random() * (ceiling + 1));
}
function sleep(ms, signal) {
  if (ms <= 0 || signal?.aborted) {
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    const finish = () => {
      clearTimeout(timeout);
      signal?.removeEventListener("abort", finish);
      resolve();
    };
    const timeout = setTimeout(finish, ms);
    signal?.addEventListener("abort", finish, { once: true });
  });
}
function isAbortError(error) {
  return error instanceof Error && (error.name === "AbortError" || error.name === "RiseonlyAbortError");
}
function testPattern(pattern, value) {
  pattern.lastIndex = 0;
  return pattern.test(value);
}
function normalizeHeaders(headers) {
  const normalized = {};
  for (const [key, value] of Object.entries(headers)) {
    normalized[key] = value;
  }
  return normalized;
}
var WebhookPayloadTooLargeError = class extends Error {
};
async function readJsonBody(req, maxBodyBytes = 1024 * 1024) {
  const chunks = [];
  let received = 0;
  for await (const chunk of req) {
    const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    received += buffer.length;
    if (received > maxBodyBytes) {
      req.resume();
      throw new WebhookPayloadTooLargeError("webhook payload is too large");
    }
    chunks.push(buffer);
  }
  if (chunks.length === 0) {
    return {};
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}
function respond(res, status, body) {
  res.statusCode = status;
  res.setHeader("Content-Type", "application/json");
  res.end(body === void 0 ? void 0 : JSON.stringify(body));
}

export { ApiClient, CANONICAL_API_PREFIX, CHAT_ACTIONS, CHAT_MEMBER_STATUSES, COMMAND_SCOPES, DEFAULT_API_BASE, IDEMPOTENCY_HEADER, RiseonlyAbortError, RiseonlyBot, RiseonlyError, RiseonlyNetworkError, RiseonlyResponseError, RiseonlyTimeoutError, SUPPORTED_METHODS, UPDATE_TYPES, WEBHOOK_SECRET_HEADER, buildInitDataCheckString, createRequestId, createWebhookHandler, deriveInitDataSecret, extractInitDataFromLaunchUrl, getStartPayload, isGroupChat, parseCommand, parseInitData, parseWebhookUpdate, serializeCommandScope, signInitData, verifyInitData, verifyWebhookSecret };
//# sourceMappingURL=index.js.map
//# sourceMappingURL=index.js.map