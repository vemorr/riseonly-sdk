declare const DEFAULT_API_BASE = "https://api.riseonly.net";
declare const CANONICAL_API_PREFIX = "/api/bot/v1";
declare const WEBHOOK_SECRET_HEADER = "x-riseonly-bot-api-secret-token";
declare const IDEMPOTENCY_HEADER = "x-request-id";
declare const SUPPORTED_METHODS: readonly ["getMe", "getStartLink", "sendMessage", "sendPhoto", "sendVideo", "sendDocument", "sendAudio", "sendVoice", "sendAnimation", "uploadMedia", "editMessageText", "deleteMessage", "sendChatAction", "getUpdates", "setWebhook", "deleteWebhook", "getWebhookInfo", "setMyCommands", "getMyCommands", "deleteMyCommands", "setMyName", "getMyName", "setMyDescription", "getMyDescription", "setMyProfilePhoto", "removeMyProfilePhoto", "answerCallbackQuery", "getChat"];
type BotApiMethod = (typeof SUPPORTED_METHODS)[number];
declare const UPDATE_TYPES: readonly ["message", "edited_message", "callback_query", "chat_member", "my_chat_member"];
type UpdateType = (typeof UPDATE_TYPES)[number];
declare const CHAT_ACTIONS: readonly ["typing", "upload_photo", "record_video", "upload_video", "record_voice", "upload_voice", "upload_document", "choose_sticker", "find_location", "record_video_note", "upload_video_note"];
type ChatAction = (typeof CHAT_ACTIONS)[number];
declare const COMMAND_SCOPES: readonly ["default", "all_private_chats", "all_group_chats", "all_chat_administrators"];
/**
 * Wire spelling of a command list scope. The app resolves the list shown in a chat
 * from the most specific scope that has commands: `chat:<chat_id>`, then
 * `all_group_chats` (groups and channels) or `all_private_chats`, then `default`.
 * Administrator scopes are stored but not used by the app's command menu yet.
 */
type CommandScope = (typeof COMMAND_SCOPES)[number] | `chat:${string}` | `chat_administrators:${string}`;
declare const CHAT_MEMBER_STATUSES: readonly ["creator", "administrator", "member", "left", "kicked"];
type ChatMemberStatus = (typeof CHAT_MEMBER_STATUSES)[number];

interface ApiResponse<T> {
    ok: true;
    result: T;
}
interface ApiErrorResponse {
    ok: false;
    error_code: number;
    description: string;
    parameters?: {
        retry_after?: number;
    };
}
type ApiEnvelope<T> = ApiResponse<T> | ApiErrorResponse;
interface Capabilities {
    platform: string;
    api_version: string;
    canonical_endpoint: string;
    compatible_endpoint: string;
    authorization: string;
    idempotency_header: string;
    webhook_secret_header: string;
    update_delivery: string[];
    mini_app_production_scheme: string;
    methods: BotApiMethod[];
}
interface ClientOptions {
    baseUrl?: string;
    fetch?: typeof fetch;
    requestTimeoutMs?: number;
    useCompatibleEndpoint?: boolean;
}
interface RequestOptions {
    requestId?: string;
    signal?: AbortSignal;
    timeoutMs?: number;
}
interface User {
    id: string;
    is_bot: boolean;
    first_name: string;
    name?: string;
    username?: string;
    tag?: string;
    user_chat_id?: string;
    bot_is_active?: boolean;
    description?: string;
    avatar_url?: string;
    banner_url?: string;
    is_premium?: boolean;
    is_official?: boolean;
    is_online?: boolean;
    last_seen?: number;
    bot_owner_id?: string;
    can_join_groups?: boolean;
    supports_inline_queries?: boolean;
    privacy_mode?: boolean;
}
interface Chat {
    id: string;
    type?: 'private' | 'group' | 'channel' | string;
    title?: string;
    username?: string;
    description?: string;
    photo?: string;
    avatar_url?: string;
    logo_url?: string;
    banner_url?: string;
    member_count?: number;
    is_public?: boolean;
    is_verified?: boolean;
}
interface MediaVariant {
    variant_type?: string;
    width?: number;
    height?: number;
    size?: number;
    file_url?: string;
    file_id?: string;
    bitrate?: number;
    quality?: string;
}
interface MediaFile {
    type?: string;
    media_type?: string;
    file_id?: string;
    file_url?: string;
    thumbnail_url?: string;
    duration?: number;
    width?: number;
    height?: number;
    file_name?: string;
    file_size?: number;
    mime_type?: string;
    bitrate?: number;
    fps?: number;
    codec?: string;
    sticker_id?: string;
    pack_id?: string;
    sticker_type?: string;
    associated_emojis?: string[];
    variants?: MediaVariant[];
}
interface MessageEntity {
    type: string;
    offset: number;
    length: number;
    url?: string;
    user?: User;
}
interface WebAppInfo {
    url: string;
    bot_id?: string;
    mini_app_id?: string;
}
interface InlineKeyboardButton {
    text: string;
    url?: string;
    callback_data?: string;
    web_app?: WebAppInfo;
}
interface ReplyKeyboardButton {
    text: string;
    request_contact?: boolean;
    request_location?: boolean;
    web_app?: WebAppInfo;
}
interface InlineKeyboardMarkup {
    inline_keyboard: InlineKeyboardButton[][];
}
interface ReplyKeyboardMarkup {
    keyboard: ReplyKeyboardButton[][];
    resize_keyboard?: boolean;
    one_time_keyboard?: boolean;
    selective?: boolean;
}
interface ReplyKeyboardRemove {
    remove_keyboard: true;
    selective?: boolean;
}
interface ForceReply {
    force_reply: true;
    selective?: boolean;
}
type ReplyMarkup = InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply;
interface WebAppData {
    data: string;
    button_text: string;
}
interface ForwardOrigin {
    chat_id: string;
    message_id: string;
    sender_id?: string;
    sender_name?: string;
    sender_logo?: string;
    date?: number;
    forward_chain_count?: number;
    original_message_id?: string;
}
interface ReactionCount {
    reaction: string;
    count: number;
    reacted_by_you?: boolean;
}
interface Message {
    message_id: string;
    date: number;
    timestamp?: number;
    chat: Chat;
    from?: User;
    sender_id?: string;
    text?: string;
    content?: string;
    original_content?: string;
    content_type?: string;
    is_edited?: boolean;
    is_bot_message?: boolean;
    edit_date?: number;
    caption?: string;
    entities?: MessageEntity[];
    reply_markup?: ReplyMarkup;
    web_app_data?: WebAppData;
    reply_to_message?: Message;
    forward_origin?: ForwardOrigin;
    via_bot?: User;
    /** Topic of a group with topics; pass it back to answer in the same topic. */
    message_thread_id?: string;
    /** Group messages: true when the message mentions this bot. */
    is_mentioned_you?: boolean;
    is_system_message?: boolean;
    temp_id?: string;
    media_items?: MediaFile[];
    photo?: MediaFile[];
    video?: MediaFile;
    video_note?: MediaFile;
    audio?: MediaFile;
    voice?: MediaFile;
    document?: MediaFile;
    animation?: MediaFile;
    sticker?: MediaFile;
    reactions?: ReactionCount[];
}
interface CallbackQuery {
    id: string;
    from: User;
    message?: Message;
    inline_message_id?: string;
    chat_instance?: string;
    data?: string;
    game_short_name?: string;
}
interface ChatMember {
    user: User;
    status: ChatMemberStatus | string;
}
/** A member status change in a group or channel. */
interface ChatMemberUpdated {
    chat: Chat;
    /** Who made the change, for example the person who added the bot to a group. */
    from: User;
    date: number;
    old_chat_member: ChatMember;
    new_chat_member: ChatMember;
}
interface Update {
    update_id: number;
    message?: Message;
    edited_message?: Message;
    callback_query?: CallbackQuery;
    chat_member?: ChatMemberUpdated;
    /** The bot itself was added to or removed from a group or channel. */
    my_chat_member?: ChatMemberUpdated;
}
interface BotCommand {
    command: string;
    description: string;
}
/** A slash command parsed from message text: `/command@bot args`. */
interface ParsedCommand {
    /** Command name without the slash, lowercased. */
    command: string;
    /** Bot tag after `@`, as typed; undefined for an unaddressed command. */
    target?: string;
    /** Text after the command token, trimmed. */
    args: string;
}
/**
 * Object form of a command scope. `{ type: 'chat', chat_id }` targets one chat and
 * is sent as `chat:<chat_id>`.
 */
type BotCommandScope = {
    type: 'default';
} | {
    type: 'all_private_chats';
} | {
    type: 'all_group_chats';
} | {
    type: 'chat';
    chat_id: string;
};
type CommandScopeInput = CommandScope | BotCommandScope;
/** One command list for `setup()`: a scope and language pair. */
interface BotCommandSet {
    commands: BotCommand[];
    scope?: CommandScopeInput;
    languageCode?: string;
}
interface WebhookInfo {
    url: string;
    has_custom_certificate: boolean;
    pending_update_count: number;
    last_error_date?: number;
    last_error_message?: string;
    max_connections?: number;
    allowed_updates?: UpdateType[];
    enabled?: boolean;
}
interface SetWebhookResult {
    url: string;
    enabled: boolean;
}
interface BotName {
    name: string;
}
interface BotDescription {
    description: string;
}
interface SetMyNameOptions extends RequestOptions {
    name: string;
}
interface SetMyDescriptionOptions extends RequestOptions {
    description: string;
}
type ProfilePhotoInput = string | {
    url: string;
};
interface SetMyProfilePhotoOptions extends RequestOptions {
    photo: ProfilePhotoInput;
}
interface SendMessageOptions extends RequestOptions {
    chat_id: string;
    text: string;
    parse_mode?: string;
    disable_notification?: boolean;
    reply_to_message_id?: string;
    /** Topic of a group with topics. */
    message_thread_id?: string;
    reply_markup?: ReplyMarkup;
}
interface SendMediaOptions extends RequestOptions {
    chat_id: string;
    caption?: string;
    disable_notification?: boolean;
    reply_to_message_id?: string;
    /** Topic of a group with topics. */
    message_thread_id?: string;
    reply_markup?: ReplyMarkup;
}
type UploadMediaType = 'image' | 'photo' | 'video' | 'audio' | 'voice' | 'document' | 'animation' | 'gif' | 'sticker';
interface UploadMediaOptions extends RequestOptions {
    /** Public HTTPS source fetched once and stored by Riseonly. */
    url: string;
    media_type: UploadMediaType;
}
interface UploadedMedia {
    file_id: string;
    file_url: string;
    media_type: string;
    mime_type: string;
    file_size: number;
    width?: number;
    height?: number;
}
interface EditMessageTextOptions extends RequestOptions {
    chat_id?: string;
    message_id?: string;
    inline_message_id?: string;
    text: string;
    parse_mode?: string;
    reply_markup?: ReplyMarkup;
}
interface DeleteMessageOptions extends RequestOptions {
    chat_id: string;
    message_id: string;
}
interface SendChatActionOptions extends RequestOptions {
    chat_id: string;
    action: ChatAction;
    /** Optional activity label rendered next to the loader. Maximum 16 characters. */
    status_text?: string;
}
interface GetUpdatesOptions extends RequestOptions {
    offset?: number;
    limit?: number;
    timeout?: number;
    allowed_updates?: UpdateType[];
}
interface SetWebhookOptions extends RequestOptions {
    url: string;
    secret_token?: string;
    max_connections?: number;
    allowed_updates?: UpdateType[];
    drop_pending_updates?: boolean;
}
interface DeleteWebhookOptions extends RequestOptions {
    drop_pending_updates?: boolean;
}
interface SetMyCommandsOptions extends RequestOptions {
    commands: BotCommand[];
    scope?: CommandScopeInput;
    language_code?: string;
}
interface GetMyCommandsOptions extends RequestOptions {
    scope?: CommandScopeInput;
    language_code?: string;
}
interface DeleteMyCommandsOptions extends RequestOptions {
    scope?: CommandScopeInput;
    language_code?: string;
}
interface AnswerCallbackQueryOptions extends RequestOptions {
    callback_query_id: string;
    text?: string;
    show_alert?: boolean;
    url?: string;
}
interface GetChatOptions extends RequestOptions {
    chat_id: string;
}
interface MediaReference {
    file_id?: string;
    url?: string;
    file_name?: string;
    mime_type?: string;
    thumbnail_url?: string;
    duration?: number;
    width?: number;
    height?: number;
}
type MediaInput = string | MediaReference;
interface PollingOptions {
    interval?: number;
    retryInitialInterval?: number;
    retryMaxInterval?: number;
    timeout?: number;
    limit?: number;
    allowed_updates?: UpdateType[];
    autoStart?: boolean;
}
interface WebhookServerOptions {
    path?: string;
    host?: string;
    port?: number;
    secretToken?: string;
    maxBodyBytes?: number;
}
interface BotOptions extends ClientOptions {
    polling?: boolean | PollingOptions;
    webhook?: false | WebhookServerOptions;
    allowed_updates?: UpdateType[];
    /**
     * The bot's own tag. `command()` uses it to skip `/command@otherbot` in groups;
     * when omitted it is read once from `getMe()` on the first addressed command.
     */
    username?: string;
}
interface BotSetupOptions {
    name?: string;
    description?: string;
    profilePhoto?: ProfilePhotoInput;
    commands?: BotCommand[];
    commandScope?: CommandScopeInput;
    languageCode?: string;
    /** Extra command lists, for example separate private and group menus. */
    commandSets?: BotCommandSet[];
    webhook?: SetWebhookOptions | false;
}
type MessageHandler = (message: Message, update: Update) => void | Promise<void>;
type EditedMessageHandler = (message: Message, update: Update) => void | Promise<void>;
type CallbackQueryHandler = (query: CallbackQuery, update: Update) => void | Promise<void>;
type TextHandler = (message: Message, match: RegExpExecArray | null, update: Update) => void | Promise<void>;
type ChatMemberHandler = (change: ChatMemberUpdated, update: Update) => void | Promise<void>;
type UpdateHandler = (update: Update) => void | Promise<void>;
type ErrorHandler = (error: unknown) => void | Promise<void>;
type PollingErrorHandler = (error: unknown) => void | Promise<void>;
type BotEventMap = {
    message: MessageHandler;
    edited_message: EditedMessageHandler;
    callback_query: CallbackQueryHandler;
    my_chat_member: ChatMemberHandler;
    chat_member: ChatMemberHandler;
    update: UpdateHandler;
    polling_error: PollingErrorHandler;
    error: ErrorHandler;
};
type BotEvent = keyof BotEventMap;

declare class ApiClient {
    readonly token: string;
    readonly baseUrl: string;
    readonly fetchImpl: typeof fetch;
    readonly requestTimeoutMs: number;
    readonly useCompatibleEndpoint: boolean;
    constructor(token: string, options?: ClientOptions);
    /**
     * Returns the platform capabilities document.
     */
    getCapabilities(signal?: AbortSignal): Promise<Capabilities>;
    /**
     * Calls a Bot API method and returns the typed result.
     */
    callMethod<T>(method: string, payload?: Record<string, unknown>, options?: RequestOptions): Promise<T>;
    /**
     * Performs a raw Bot API request and returns the full envelope.
     */
    request<T>(method: string, payload?: Record<string, unknown>, options?: RequestOptions): Promise<ApiEnvelope<T> & {
        ok: true;
        result: T;
    }>;
    getMe(options?: RequestOptions): Promise<User>;
    /** Returns this bot's public link, optionally carrying an opaque start parameter. */
    getStartLink(startParam?: string, options?: RequestOptions): Promise<string>;
    sendMessage(options: SendMessageOptions): Promise<Message>;
    sendPhoto(photo: MediaInput, options: SendMediaOptions): Promise<Message>;
    sendVideo(video: MediaInput, options: SendMediaOptions): Promise<Message>;
    sendDocument(document: MediaInput, options: SendMediaOptions): Promise<Message>;
    sendAudio(audio: MediaInput, options: SendMediaOptions): Promise<Message>;
    sendVoice(voice: MediaInput, options: SendMediaOptions): Promise<Message>;
    sendAnimation(animation: MediaInput, options: SendMediaOptions): Promise<Message>;
    uploadMedia(options: UploadMediaOptions): Promise<UploadedMedia>;
    editMessageText(options: EditMessageTextOptions): Promise<Message>;
    deleteMessage(options: DeleteMessageOptions): Promise<boolean>;
    sendChatAction(options: SendChatActionOptions): Promise<boolean>;
    getUpdates(options?: GetUpdatesOptions): Promise<Update[]>;
    setWebhook(options: SetWebhookOptions): Promise<SetWebhookResult>;
    deleteWebhook(options?: DeleteWebhookOptions): Promise<boolean>;
    getWebhookInfo(options?: RequestOptions): Promise<WebhookInfo>;
    setMyCommands(options: SetMyCommandsOptions): Promise<boolean>;
    getMyCommands(options?: GetMyCommandsOptions): Promise<BotCommand[]>;
    deleteMyCommands(options?: DeleteMyCommandsOptions): Promise<boolean>;
    setMyName(options: SetMyNameOptions): Promise<boolean>;
    getMyName(options?: RequestOptions): Promise<BotName>;
    setMyDescription(options: SetMyDescriptionOptions): Promise<boolean>;
    getMyDescription(options?: RequestOptions): Promise<BotDescription>;
    setMyProfilePhoto(options: SetMyProfilePhotoOptions): Promise<boolean>;
    removeMyProfilePhoto(options?: RequestOptions): Promise<boolean>;
    answerCallbackQuery(options: AnswerCallbackQueryOptions): Promise<boolean>;
    getChat(options: GetChatOptions): Promise<Chat>;
    private sendMedia;
    private normalizeMedia;
    private buildMethodUrl;
    private fetchJson;
}

declare class RiseonlyBot extends ApiClient {
    private readonly listeners;
    private readonly configuredUsername?;
    private botInfoTask?;
    private pollingOptions;
    private webhookOptions?;
    private polling;
    private pollingAbort?;
    private pollingTask?;
    private offset;
    private webhookServer?;
    constructor(token: string, options?: BotOptions);
    /**
     * Registers an event listener.
     */
    on<T extends BotEvent>(event: T, handler: BotEventMap[T]): this;
    /**
     * Removes a previously registered listener.
     */
    off<T extends BotEvent>(event: T, handler: BotEventMap[T]): this;
    /**
     * Registers a one-time event listener.
     */
    once<T extends BotEvent>(event: T, handler: BotEventMap[T]): this;
    /**
     * Handles slash commands in private chats and groups. In a group, `/command@otherbot`
     * is addressed to another bot and skipped; `/command` and `/command@thisbot` run.
     */
    command(commands: string | string[], handler: BotEventMap['message']): this;
    /**
     * Returns this bot's profile from `getMe()`, read once and cached.
     */
    getBotInfo(refresh?: boolean): Promise<User>;
    private isOwnTag;
    hears(trigger: string | RegExp, handler: TextHandler): this;
    action(trigger: string | RegExp, handler: BotEventMap['callback_query']): this;
    catch(handler: BotEventMap['error']): this;
    setup(options: BotSetupOptions): Promise<void>;
    /**
     * Starts long polling for bot updates.
     */
    startPolling(options?: PollingOptions): Promise<void>;
    /**
     * Stops long polling.
     */
    stopPolling(): Promise<void>;
    launch(options?: PollingOptions): Promise<void>;
    stop(): Promise<void>;
    /**
     * Starts a built-in HTTP server that receives webhook updates.
     */
    startWebhook(options?: WebhookServerOptions): Promise<void>;
    /**
     * Stops the built-in webhook server.
     */
    stopWebhook(): Promise<void>;
    /**
     * Processes a single update and dispatches events.
     */
    processUpdate(update: Update): Promise<void>;
    /**
     * Replies to a message in its chat, and in its topic when the group has topics.
     */
    reply(message: Message, text: string, extra?: Record<string, unknown>): Promise<Message>;
    /**
     * Answers a callback query and optionally sends a toast.
     */
    answer(query: CallbackQuery, text?: string, showAlert?: boolean): Promise<boolean>;
    private pollLoop;
    private emit;
    private emitError;
}

declare class RiseonlyError extends Error {
    readonly code: number;
    readonly retryAfter?: number;
    readonly response?: unknown;
    constructor(message: string, code: number, retryAfter?: number, response?: unknown);
    static fromApiResponse(body: {
        error_code: number;
        description: string;
        parameters?: {
            retry_after?: number;
        };
    }): RiseonlyError;
}
declare class RiseonlyNetworkError extends RiseonlyError {
    readonly cause?: unknown;
    constructor(message: string, cause?: unknown, code?: number);
}
declare class RiseonlyTimeoutError extends RiseonlyNetworkError {
    constructor(message?: string);
}
declare class RiseonlyAbortError extends RiseonlyNetworkError {
    constructor(message?: string, cause?: unknown);
}
declare class RiseonlyResponseError extends RiseonlyNetworkError {
    readonly status: number;
    readonly body?: string;
    constructor(message: string, status: number, body?: string);
}

interface WebhookRequest {
    headers: Record<string, string | string[] | undefined>;
    body: unknown;
}
/**
 * Parses a webhook request body into an Update object.
 */
declare function parseWebhookUpdate(body: unknown): Update;
/**
 * Verifies the webhook secret header sent by Riseonly.
 */
declare function verifyWebhookSecret(headers: Record<string, string | string[] | undefined>, secretToken?: string): boolean;
/**
 * Creates a minimal request handler for frameworks like Express or Fastify.
 */
declare function createWebhookHandler(options: {
    secretToken?: string;
    onUpdate: (update: Update) => void | Promise<void>;
    onError?: (error: unknown) => void | Promise<void>;
}): (request: WebhookRequest) => Promise<{
    status: number;
    body?: unknown;
}>;

/**
 * Reads an opaque parameter from `/start <payload>` (including addressed commands).
 * Returns undefined for a plain start or malformed payload. This is user input,
 * not proof of a link visit or authorization; resolve it against your own records.
 */
declare function getStartPayload(message: Pick<Message, 'text'>): string | undefined;

/**
 * Parses `/command`, `/command args` and the group form `/command@bot args`.
 * Returns undefined when the text does not start with a command token.
 */
declare function parseCommand(text: string | undefined): ParsedCommand | undefined;
/** True for group and channel chats, where several bots and people share one chat. */
declare function isGroupChat(chat: Pick<Chat, 'type'> | undefined): boolean;
/**
 * Converts a command scope to its wire spelling. The object form
 * `{ type: 'chat', chat_id }` becomes `chat:<chat_id>`, the key the app resolves.
 */
declare function serializeCommandScope(scope: CommandScopeInput | undefined): string | undefined;
interface InitDataFields {
    [key: string]: string;
}
/**
 * Parses URL-encoded init data into key/value fields.
 */
declare function parseInitData(encoded: string): InitDataFields;
/**
 * Builds the data check string used for init data signature verification.
 */
declare function buildInitDataCheckString(fields: InitDataFields): string;
/**
 * Derives the HMAC secret from a bot token.
 */
declare function deriveInitDataSecret(botToken: string): Buffer;
/**
 * Computes the expected init data hash for a bot token.
 */
declare function signInitData(botToken: string, dataCheckString: string): string;
/**
 * Verifies signed mini app init data.
 */
declare function verifyInitData(botToken: string, encoded: string): InitDataFields;
/**
 * Extracts init data from a launch URL hash fragment.
 */
declare function extractInitDataFromLaunchUrl(launchUrl: string): string | null;
/**
 * Creates a random idempotency key for Bot API requests.
 */
declare function createRequestId(): string;

export { type AnswerCallbackQueryOptions, ApiClient, type ApiEnvelope, type ApiErrorResponse, type ApiResponse, type BotApiMethod, type BotCommand, type BotCommandScope, type BotCommandSet, type BotDescription, type BotEvent, type BotEventMap, type BotName, type BotOptions, type BotSetupOptions, CANONICAL_API_PREFIX, CHAT_ACTIONS, CHAT_MEMBER_STATUSES, COMMAND_SCOPES, type CallbackQuery, type CallbackQueryHandler, type Capabilities, type Chat, type ChatAction, type ChatMember, type ChatMemberHandler, type ChatMemberStatus, type ChatMemberUpdated, type ClientOptions, type CommandScope, type CommandScopeInput, DEFAULT_API_BASE, type DeleteMessageOptions, type DeleteMyCommandsOptions, type DeleteWebhookOptions, type EditMessageTextOptions, type EditedMessageHandler, type ErrorHandler, type ForceReply, type ForwardOrigin, type GetChatOptions, type GetMyCommandsOptions, type GetUpdatesOptions, IDEMPOTENCY_HEADER, type InlineKeyboardButton, type InlineKeyboardMarkup, type MediaFile, type MediaInput, type MediaReference, type MediaVariant, type Message, type MessageEntity, type MessageHandler, type ParsedCommand, type PollingErrorHandler, type PollingOptions, type ProfilePhotoInput, type ReactionCount, type ReplyKeyboardButton, type ReplyKeyboardMarkup, type ReplyKeyboardRemove, type ReplyMarkup, type RequestOptions, RiseonlyAbortError, RiseonlyBot, RiseonlyError, RiseonlyNetworkError, RiseonlyResponseError, RiseonlyTimeoutError, SUPPORTED_METHODS, type SendChatActionOptions, type SendMediaOptions, type SendMessageOptions, type SetMyCommandsOptions, type SetMyDescriptionOptions, type SetMyNameOptions, type SetMyProfilePhotoOptions, type SetWebhookOptions, type SetWebhookResult, type TextHandler, UPDATE_TYPES, type Update, type UpdateHandler, type UpdateType, type UploadMediaOptions, type UploadMediaType, type UploadedMedia, type User, WEBHOOK_SECRET_HEADER, type WebAppData, type WebAppInfo, type WebhookInfo, type WebhookServerOptions, buildInitDataCheckString, createRequestId, createWebhookHandler, deriveInitDataSecret, extractInitDataFromLaunchUrl, getStartPayload, isGroupChat, parseCommand, parseInitData, parseWebhookUpdate, serializeCommandScope, signInitData, verifyInitData, verifyWebhookSecret };
