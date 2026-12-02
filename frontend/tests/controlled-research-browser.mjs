/** Explicit local SYNTHETIC Stage 8C browser check; refuses unmarked/live APIs. */
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { randomUUID } from 'node:crypto'

const root = resolve(import.meta.dirname, '../..')
const base = process.env.STAGE8C_BACKEND_URL || 'http://127.0.0.1:8059'
const url = process.env.STAGE8C_FRONTEND_URL || 'http://127.0.0.1:5259'
for (const value of [base, url]) {
  const parsed = new URL(value)
  assert(parsed.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(parsed.hostname), 'Loopback SYNTHETIC fixture only')
}
const statusResponse = await fetch(base + '/api/chat/status')
assert.equal(statusResponse.headers.get('x-bcai-synthetic-stage8c'), 'true')
const status = await statusResponse.json()
assert(status.available && status.provider_configured && status.research_message.includes('SYNTHETIC SOFTWARE TEST ONLY'))
const question = 'Quote original BNS commencement notification paragraph'
const expectedResponse = await fetch(base + '/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: question }) })
assert.equal(expectedResponse.status, 200)
const expected = await expectedResponse.json()
assert(expected.citations.length === 1 && expected.citations[0].title.includes('SYNTHETIC'))
const profile = join(root, 'backend/data/test-runs', 'stage8c-chrome-' + randomUUID().slice(0, 8))
await mkdir(profile, { recursive: true })
const chrome = spawn(process.env.CHROME_BINARY || 'C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank',
], { windowsHide: true, stdio: 'ignore' })
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
let socket, session, id = 0
const pending = new Map(), checks = []
let leakedAuthorization = false
function rpc(method, params = {}, browser = false) {
  const requestId = ++id
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Error('CDP timeout: ' + method)), 15000)
    pending.set(requestId, { resolve: value => { clearTimeout(timer); resolve(value) }, reject })
    socket.send(JSON.stringify({ id: requestId, method, params, ...(session && !browser ? { sessionId: session } : {}) }))
  })
}
async function evaluate(expression) {
  const result = await rpc('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  assert(!result.exceptionDetails, 'Browser expression failed')
  return result.result.value
}
async function until(expression) {
  for (let n = 0; n < 200; n++) { if (await evaluate('Boolean(' + expression + ')')) return; await pause(100) }
  throw Error('Timed out: ' + expression)
}
async function ask(value) {
  await evaluate(`(() => {const e=document.querySelector('#legal-question');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(e,${JSON.stringify(value)});e.dispatchEvent(new Event('input',{bubbles:true}));})()`)
  await until('!document.querySelector(".send-button").disabled')
  await evaluate('document.querySelector(".send-button").click()')
  await until('document.querySelector(".chat-message.assistant") && !document.querySelector(".chat-progress")')
}
async function clear() {
  await evaluate('document.querySelector(".clear-chat").click()')
  await until('!document.querySelector(".chat-message")')
}
try {
  let info
  for (let n = 0; n < 150; n++) { try { info = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).trim().split('\n'); break } catch { await pause(100) } }
  assert(info)
  socket = new WebSocket('ws://127.0.0.1:' + info[0].trim() + info[1].trim())
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }) })
  socket.addEventListener('message', event => {
    const value = JSON.parse(event.data)
    if (pending.has(value.id)) { const p = pending.get(value.id); pending.delete(value.id); value.error ? p.reject(Error(value.error.message)) : p.resolve(value.result) }
    if (value.method === 'Network.requestWillBeSent' && Object.keys(value.params.request.headers).some(h => h.toLowerCase() === 'authorization')) leakedAuthorization = true
  })
  const target = await rpc('Target.createTarget', { url: 'about:blank' }, true)
  session = (await rpc('Target.attachToTarget', { targetId: target.targetId, flatten: true }, true)).sessionId
  await rpc('Page.enable'); await rpc('Runtime.enable'); await rpc('Network.enable')
  await rpc('Page.navigate', { url })
  await until('document.querySelector(".connection-connected") && document.querySelector("#legal-question")')
  await ask(question)
  const answer = await evaluate('document.querySelector(".chat-message.assistant").textContent')
  assert(answer.includes('Model-composed explanation') && answer.includes('not a quotation') && answer.includes('Exact original quotations:'))
  assert(answer.includes(expected.citations[0].quote) && answer.includes('applicability remain unknown'))
  checks.push('Browser to controlled API: bounded composed explanation visibly separate from exact synthetic quotation')
  await until('document.querySelector(".citation-card")')
  const card = await evaluate('document.querySelector(".citation-card").textContent')
  assert(card.includes('SYNTHETIC') && card.includes('S.O. 850(E)') && card.includes('Physical PDF page 1') && card.includes('2000-01-01'))
  assert.equal(await evaluate('document.querySelector(".citation-card a").getAttribute("href")'), expected.citations[0].source_url + '#page=1')
  checks.push('Canonical citation metadata, exact quotation and official-URL syntax reference preserved; no source link followed')
  await clear()
  await ask('Compare original BNS and BNSS commencement notification paragraphs')
  await until('document.querySelectorAll(".citation-card").length === 2')
  const comparison = await evaluate('document.querySelector(".chat-message.assistant").textContent')
  assert(comparison.includes('First Schedule') && comparison.includes('provision of sub-section (2)'))
  checks.push('Cross-notification comparison preserves both complete distinct synthetic qualifiers')
  await clear()
  await ask('Is BNS section 106(2) in force today?')
  const insufficient = await evaluate('document.querySelector(".chat-message.assistant").textContent')
  assert(insufficient.includes('insufficient_current_evidence'))
  assert.equal(await evaluate('document.querySelectorAll(".citation-card").length'), 0)
  checks.push('Current-law question abstains visibly and renders no invented citation')
  await rpc('Emulation.setDeviceMetricsOverride', { width: 320, height: 820, deviceScaleFactor: 1, mobile: true })
  assert(await evaluate('document.documentElement.scrollWidth <= window.innerWidth'))
  assert(!leakedAuthorization)
  checks.push('320px layout stays within viewport; no browser bearer token')
  const result = { synthetic_only: true, live_provider: false, real_microphone_tested: false, checks, authorization_exposed: leakedAuthorization }
  await mkdir(join(root, 'frontend/.qa'), { recursive: true })
  await writeFile(join(root, 'frontend/.qa/stage8c-controlled-browser.json'), JSON.stringify(result, null, 2))
  console.log(JSON.stringify(result))
} finally {
  if (socket?.readyState === WebSocket.OPEN) { try { await rpc('Browser.close', {}, true) } catch { /* task-owned browser may have closed */ } }
  socket?.close(); chrome.kill()
}
