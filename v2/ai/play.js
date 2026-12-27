// An LLM plays stage 1-1: it plans a few button presses, the game pauses while it thinks, a failure rewinds.
//   node play.js            real run (at most 50 requests, fewer with MAX_REQUESTS; OPENROUTER_API_KEY from ../../.env)
//   node play.js --resume RUN_DIR   redo that run's turns (no requests), then carry on from there
//   node play.js --dry      fixed "run right and hop" plan, no requests
const fs = require('fs'), path = require('path');
const { boot, replay, level } = require('./game');

const DRY = process.argv.includes('--dry');
const MAX_REQUESTS = Math.min(50, Number(process.env.MAX_REQUESTS ?? 50));   // every HTTP attempt counts, failed ones too
const MIN_GAP_MS = 3500;                    // free models: 20 requests a minute
const MODELS = (process.env.MODELS || 'nvidia/nemotron-3.5-lightning:free,nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free').split(',');
if (MODELS.some(m => !m.endsWith(':free'))) throw new Error('only :free models are allowed');

const SYSTEM = `You control Barry, a dog, in a side-scrolling platform game. Reach the goal column by moving right.
You see a tile map. @ = Barry (standing height = one tile). . = empty. g = ground, S R P T M B ? = solid blocks and pipes. o = carrot. E = enemy.
A hole in the g rows is a pit: falling in fails. Touching an enemy from the side fails; landing on it from above defeats it.
The game is paused while you think. You answer with a short plan of held buttons. Buttons: "right", "left", "a" (jump), "b" (run). 60 frames = 1 second.
Speeds: walking about 1.6 px/frame, running 2.5 px/frame; one tile = 16 px; speed builds up gradually.
Jumping: holding "a" 30 frames from walking clears about 4 tiles up and 4 across; while running about 4.5 up and 7 across.
A short press (4 frames) is about 2 tiles up, 3 across. "a" only triggers a new jump when newly pressed on the ground.
Keep "right" held during a jump. Jump 1-2 tiles before a pit, wall or enemy.
Reply with JSON only, no other text: {"plan":[{"keys":["right"],"frames":30},{"keys":["right","a"],"frames":24}],"why":"short"}
1 to 4 steps, 120 frames in total at most. When an enemy or pit is near, use a shorter plan.`;

function apiKey() {
  const env = fs.readFileSync(path.join(__dirname, '..', '..', '.env'), 'utf8');
  const m = env.match(/^OPENROUTER_API_KEY=(.+)$/m);
  if (!m) throw new Error('OPENROUTER_API_KEY not found in .env');
  return m[1].trim();
}

function parsePlan(text) {
  const m = String(text).replace(/<think>[\s\S]*?<\/think>/g, '').match(/\{[\s\S]*\}/);
  if (!m) return null;
  let o; try { o = JSON.parse(m[0]); } catch { return null; }
  if (!Array.isArray(o.plan)) return null;
  let total = 0;
  const plan = [];
  for (const s of o.plan.slice(0, 4)) {
    const keys = (Array.isArray(s.keys) ? s.keys : []).map(k => String(k).toLowerCase()).filter(k => ['right', 'left', 'a', 'b'].includes(k));
    const frames = Math.max(0, Math.min(120 - total, Math.round(Number(s.frames) || 0)));
    if (frames) { plan.push({ keys, frames }); total += frames; }
  }
  return plan.length ? { plan, why: String(o.why || '').slice(0, 200) } : null;
}
const describe = plan => plan.map(s => `${s.keys.join('+') || 'none'} ${s.frames}`).join(', ');

// the turns recorded by an earlier run; replaying them rebuilds its checkpoints and failure notes
function recorded(dir) {
  return fs.readFileSync(path.join(dir, 'log.jsonl'), 'utf8').trim().split('\n').map(l => JSON.parse(l)).filter(o => o.turn).map(o => ({
    to: o.to, why: o.why,
    plan: o.plan.split(', ').map(s => { const [keys, frames] = s.split(' '); return { keys: keys === 'none' ? [] : keys.split('+'), frames: Number(frames) }; }),
  }));
}

// run a plan, then let Barry land; stops early on failure or the goal
function execute(g, plan) {
  let prevA = false, last = [];
  const press = keys => { g.step(keys); return g.failed() || g.won(); };
  for (const s of plan) {
    if (prevA && s.keys.includes('a') && g.onGround()) { if (press(s.keys.filter(k => k !== 'a')) || press(s.keys.filter(k => k !== 'a'))) return; }
    for (let i = 0; i < s.frames; i++) if (press(s.keys)) return;
    prevA = s.keys.includes('a'); last = s.keys;
  }
  for (let i = 0; i < 90 && !g.onGround(); i++) if (press(last.filter(k => k !== 'a'))) return;
  for (let i = 0; i < 2; i++) if (press(last.filter(k => k !== 'a'))) return;   // a hit can register a frame late
}

async function main() {
  const out = path.join(__dirname, 'runs', new Date().toISOString().replace(/[:.]/g, '-') + (DRY ? '-dry' : ''));
  fs.mkdirSync(out, { recursive: true });
  const log = o => fs.appendFileSync(path.join(out, 'log.jsonl'), JSON.stringify(o) + '\n');
  const key = DRY ? null : apiKey();
  const from = process.argv.indexOf('--resume');
  const past = from < 0 ? [] : recorded(process.argv[from + 1]);
  let used = 0, model = 0, bad = 0, lastCall = 0;

  async function ask(prompt) {
    if (past.length) return past.shift();
    if (DRY) return { plan: [{ keys: ['right', 'b'], frames: 25 }, { keys: ['right', 'b', 'a'], frames: 20 }], why: 'dry' };
    while (used < MAX_REQUESTS && model < MODELS.length) {
      await new Promise(r => setTimeout(r, Math.max(0, lastCall + MIN_GAP_MS - Date.now())));
      lastCall = Date.now(); used++;
      const name = MODELS[model];
      let error, text, finish;
      try {
        const res = await fetch('https://openrouter.ai/api/v1/chat/completions', {
          method: 'POST', signal: AbortSignal.timeout(120000),
          headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
          body: JSON.stringify({ model: name, max_tokens: 4000, reasoning: { enabled: false }, messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: prompt }] }),
        });
        const body = await res.json();
        text = body.choices?.[0]?.message?.content;
        finish = body.choices?.[0]?.finish_reason;
        if (!res.ok || body.error) error = `HTTP ${res.status} ${body.error?.message || ''} ${body.error?.metadata?.raw || ''}`.slice(0, 300);
      } catch (e) { error = e.message; }
      const plan = error ? null : parsePlan(text);
      log({ request: used, model: name, seconds: (Date.now() - lastCall) / 1000, error, finish, reply: text });
      if (plan) { bad = 0; return plan; }
      console.log(`#${used} ${name}: ${error || 'unreadable reply'}`);
      if (error?.startsWith('HTTP 404') || ++bad >= 3) { bad = 0; model++; }
      else if (error?.startsWith('HTTP 429')) await new Promise(r => setTimeout(r, 20000));
    }
    return null;
  }

  let g = boot(), best = g.column(), turns = 0;
  const stack = [{ frames: 0, column: best, failures: [] }];
  while (!g.won() && turns < (DRY ? 200 : 1000)) {
    const cp = stack[stack.length - 1];
    const failed = cp.failures.length ? '\nThese plans were already tried from exactly this spot and FAILED. Do something clearly different:\n' +
      cp.failures.slice(-4).map(f => '- ' + f).join('\n') : '';
    const answer = await ask(g.view() + failed + '\nYour plan?');
    if (!answer) break;
    turns++;
    const before = g.column();
    execute(g, answer.plan);
    const at = g.column();
    if (answer.to !== undefined && answer.to !== at) throw new Error(`resume diverged at turn ${turns}: column ${at}, log says ${answer.to}`);
    best = Math.max(best, at);
    const bad_ = g.failed();
    log({ turn: turns, from: before, to: at, plan: describe(answer.plan), why: answer.why, failed: bad_ });
    console.log(`turn ${turns} (${used} req) col ${before} -> ${at}${bad_ ? ' FAILED' : ''}  [${describe(answer.plan)}]`);
    if (bad_) {
      g.screenshot(path.join(out, `fail-${String(turns).padStart(3, '0')}.png`));
      cp.failures.push(`${describe(answer.plan)} (failed near column ${at})`);
      // three failures from one spot: the trouble started earlier, go back one more
      if (cp.failures.length >= 3 && stack.length > 1) {
        stack.pop();
        stack[stack.length - 1].failures.push(`a plan that led to column ${cp.column}, where every follow-up failed`);
      }
      g = replay(g.inputs.slice(0, stack[stack.length - 1].frames));
    } else if (g.onGround() || g.won()) {
      stack.push({ frames: g.inputs.length, column: at, failures: [] });
    }
    fs.writeFileSync(path.join(out, 'inputs.json'), JSON.stringify(g.inputs));
  }
  g.screenshot(path.join(out, 'last.png'));
  const summary = { won: g.won(), bestColumn: best, goalColumn: level.goal, turns, requests: used, model: MODELS[Math.min(model, MODELS.length - 1)], out };
  log({ summary });
  console.log(JSON.stringify(summary, null, 1));
}
main().catch(e => { console.error(e.message); process.exit(1); });
