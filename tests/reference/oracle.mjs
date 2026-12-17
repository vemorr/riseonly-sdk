// Calls the checked-in protocol reference. stdin/stdout are JSON only.
import * as sdk from './baseline.mjs';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const cases = JSON.parse(input);
const output = [];
for (const entry of cases) {
  const calls = [];
  try {
    let result;
    if (entry.kind === 'exports') {
      result = Object.keys(sdk);
    } else if (entry.kind === 'utility') {
      result = await sdk[entry.name](...entry.args);
    } else if (entry.kind === 'webhook') {
      const errors = [];
      const updates = [];
      const handler = sdk.createWebhookHandler({
        secretToken: entry.secret,
        onUpdate: (update) => { updates.push(update); if (entry.fail) throw new Error('handler failed'); },
        onError: (error) => { errors.push(error.message); if (entry.errorFail) throw new Error('observer failed'); },
      });
      result = {response: await handler(entry.request), updates, errors};
    } else {
      const client = new sdk.RiseonlyBot(' test.token ', {
        baseUrl: 'https://example.test/',
        ...entry.options,
        fetch: async (url, init) => {
          calls.push({url, method: init.method, headers: init.headers,
            ...(init.body ? {body: JSON.parse(init.body)} : {})});
          const body = (entry.responses && calls.length <= entry.responses.length) ? entry.responses[calls.length - 1] : ('response' in entry ? entry.response : {ok: true, result: {value: 7}});
          return new Response(typeof body === 'string' ? body : JSON.stringify(body), {status: entry.status ?? 200});
        },
      });
      result = await client[entry.name](...(entry.args ?? []));
    }
    output.push({result: result ?? null, calls});
  } catch (error) {
    output.push({error: {message: error.message, ...(error.code !== undefined ? {code: error.code} : {}),
      ...(error.status !== undefined ? {status: error.status} : {}),
      ...(error.retryAfter !== undefined ? {retryAfter: error.retryAfter} : {}),
      ...(error.body !== undefined ? {body: error.body} : {})}, calls});
  }
}
process.stdout.write(JSON.stringify(output));
