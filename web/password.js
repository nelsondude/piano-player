// The one shared family password, and the cookie that shows it was entered.
export async function token(password) {
  const key = await crypto.subtle.importKey(
    'raw',
    new TextEncoder().encode(password),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  const mac = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode('piano-radio-v1'));
  return [...new Uint8Array(mac)].map(b => b.toString(16).padStart(2, '0')).join('');
}
export const allowed = (request, expected) =>
  (request.headers.get('cookie') ?? '').split(/;\s*/).includes(`piano=${expected}`);
