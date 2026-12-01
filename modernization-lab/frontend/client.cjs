async function request(path, method = 'GET', body, key) {
  const response = await fetch(path, {
    method,
    headers: {'Content-Type': 'application/json', ...(key ? {'Idempotency-Key': key} : {})},
    ...(body === undefined ? {} : {body: JSON.stringify(body)})
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}
module.exports = {request};
