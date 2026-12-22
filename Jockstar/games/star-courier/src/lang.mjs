// A small language that compiles to Scratch blocks, so the game logic reads like code.
//   global a, b;  list q;  local v;  on flag { }  on clone { }  on msg name { }  def name(x, y) { }
//   = += if else while repeat forever, [list] indexing from 1, and the calls in CALLS and REPORTERS below.
import { createHash } from 'node:crypto';

const TOKEN = /\s+|\/\/[^\n]*|(\d+\.?\d*|\.\d+)|("[^"]*")|([A-Za-z_]\w*)|(\+=|-=|\*=|==|!=|<=|>=|&&|\|\||[-+*/%<>=!(){}[\],;.])/gy;

function tokenize(src) {
  const out = [];
  TOKEN.lastIndex = 0;
  while (TOKEN.lastIndex < src.length) {
    const at = TOKEN.lastIndex, m = TOKEN.exec(src);
    if (!m) throw new Error(`Bad character near: ${src.slice(at, at + 40)}`);
    if (m[1]) out.push({ t: 'num', v: Number(m[1]), at });
    else if (m[2]) out.push({ t: 'str', v: m[2].slice(1, -1), at });
    else if (m[3]) out.push({ t: 'id', v: m[3], at });
    else if (m[4]) out.push({ t: m[4], v: m[4], at });
  }
  return out;
}

const num = v => ({ kind: 'num', v }), str = v => ({ kind: 'str', v });
const block = (op, inputs = {}, extra = {}) => ({ kind: 'block', op, inputs, ...extra });
const bool = (op, inputs) => block(op, inputs, { bool: true });
const not = a => bool('operator_not', { OPERAND: a });
const mathop = name => a => block('operator_mathop', { NUM: a }, { fields: { OPERATOR: [name, null] } });
const menu = (op, field, value) => ({ kind: 'menu', op, field, value });

const REPORTERS = {
  random: (a, b) => block('operator_random', { FROM: a, TO: b }),
  round: a => block('operator_round', { NUM: a }),
  abs: mathop('abs'), sqrt: mathop('sqrt'), floor: mathop('floor'), sin: mathop('sin'), cos: mathop('cos'), atan: mathop('atan'),
  letter: (n, s) => block('operator_letter_of', { LETTER: n, STRING: s }),
  len: s => block('operator_length', { STRING: s }),
  join: (a, b, ...rest) => (rest.length ? REPORTERS.join(REPORTERS.join(a, b), ...rest) : block('operator_join', { STRING1: a, STRING2: b })),
  key: k => bool('sensing_keypressed', { KEY_OPTION: menu('sensing_keyoptions', 'KEY_OPTION', k) }),
  read: k => block('jockstar_read', { KEY: k }),
  unlocked: k => bool('jockstar_unlocked', { ID: k }),
};
const VALUES = {
  x: block('motion_xposition'), y: block('motion_yposition'), mouseX: block('sensing_mousex'), mouseY: block('sensing_mousey'), mouseDown: bool('sensing_mousedown'),
  connected: bool('jockstar_connected'), playerName: block('jockstar_playerName'),
};
const effect = name => v => block('looks_seteffectto', { VALUE: v }, { fields: { EFFECT: [name, null] } });
const CALLS = {
  goto: (x, y) => block('motion_gotoxy', { X: x, Y: y }),
  point: d => block('motion_pointindirection', { DIRECTION: d }),
  size: s => block('looks_setsizeto', { SIZE: s }),
  costume: c => block('looks_switchcostumeto', { COSTUME: menu('looks_costume', 'COSTUME', c) }),
  backdrop: c => block('looks_switchbackdropto', { BACKDROP: menu('looks_backdrops', 'BACKDROP', c) }),
  show: () => block('looks_show'), hide: () => block('looks_hide'),
  ghost: effect('GHOST'), bright: effect('BRIGHTNESS'), color: effect('COLOR'),
  clone: () => block('control_create_clone_of', { CLONE_OPTION: menu('control_create_clone_of_menu', 'CLONE_OPTION', str('_myself_')) }),
  die: () => block('control_delete_this_clone'),
  play: s => block('sound_play', { SOUND_MENU: menu('sound_sounds_menu', 'SOUND_MENU', s) }),
  playWait: s => block('sound_playuntildone', { SOUND_MENU: menu('sound_sounds_menu', 'SOUND_MENU', s) }),
  volume: v => block('sound_setvolumeto', { VOLUME: v }),
  wait: s => block('control_wait', { DURATION: s }),
  push: (l, v) => block('data_addtolist', { ITEM: v }, { list: l }),
  removeFirst: l => block('data_deleteoflist', { INDEX: num(1) }, { list: l }),
  empty: l => block('data_deletealloflist', {}, { list: l }),
  save: (k, v) => block('jockstar_save', { KEY: k, VALUE: v }),
  unlock: k => block('jockstar_unlock', { ID: k }),
  progress: (k, v) => block('jockstar_progress', { ID: k, VALUE: v }),
  presence: t => block('jockstar_presence', { TEXT: t }),
};
const BINARY = {
  '+': (a, b) => block('operator_add', { NUM1: a, NUM2: b }), '-': (a, b) => block('operator_subtract', { NUM1: a, NUM2: b }),
  '*': (a, b) => block('operator_multiply', { NUM1: a, NUM2: b }), '/': (a, b) => block('operator_divide', { NUM1: a, NUM2: b }),
  '%': (a, b) => block('operator_mod', { NUM1: a, NUM2: b }),
  '<': (a, b) => bool('operator_lt', { OPERAND1: a, OPERAND2: b }), '>': (a, b) => bool('operator_gt', { OPERAND1: a, OPERAND2: b }),
  '==': (a, b) => bool('operator_equals', { OPERAND1: a, OPERAND2: b }), '!=': (a, b) => not(BINARY['=='](a, b)),
  '<=': (a, b) => not(BINARY['>'](a, b)), '>=': (a, b) => not(BINARY['<'](a, b)),
  '&&': (a, b) => bool('operator_and', { OPERAND1: a, OPERAND2: b }), '||': (a, b) => bool('operator_or', { OPERAND1: a, OPERAND2: b }),
};
const LEVELS = [['||'], ['&&'], ['==', '!=', '<', '>', '<=', '>='], ['+', '-'], ['*', '/', '%']];

class Parser {
  constructor(src, scope) { this.src = src; this.toks = tokenize(src); this.i = 0; this.scope = scope; this.params = null; }
  get tok() { return this.toks[this.i] ?? { t: 'end', at: this.src.length }; }
  fail(m) { const line = this.src.slice(0, this.tok.at).split('\n').length; throw new Error(`Line ${line}: ${m} (at "${this.tok.v ?? 'end'}")`); }
  is(t) { return this.tok.t === t; }
  word(w) { return this.is('id') && this.tok.v === w; }
  eat(t) { if (!this.is(t)) this.fail(`expected ${t}`); return this.toks[this.i++].v; }
  maybe(t) { if (this.is(t)) { this.i++; return true; } return false; }

  program() {
    const hats = [];
    while (this.i < this.toks.length) {
      const w = this.eat('id');
      if (w === 'global' || w === 'local' || w === 'list') {
        do { this.scope[w === 'list' ? 'lists' : w === 'global' ? 'globals' : 'locals'].add(this.eat('id')); } while (this.maybe(','));
        this.eat(';');
      } else if (w === 'on') {
        const e = this.eat('id');
        if (e === 'flag') hats.push({ hat: block('event_whenflagclicked'), body: this.body() });
        else if (e === 'clone') hats.push({ hat: block('control_start_as_clone'), body: this.body() });
        else this.fail('unknown event');
      } else if (w === 'def') {
        const name = this.eat('id'), params = [];
        this.eat('(');
        while (!this.maybe(')')) { params.push(this.eat('id')); this.maybe(','); }
        this.params = params;
        hats.push({ def: name, params, body: this.body() });
        this.params = null;
      } else this.fail('unknown declaration');
    }
    return hats;
  }
  body() { this.eat('{'); const out = []; while (!this.maybe('}')) out.push(this.statement()); return out; }
  statement() {
    const w = this.eat('id');
    if (w === 'if') {
      this.eat('('); const c = this.expr(); this.eat(')');
      const then = this.body();
      if (!this.word('else')) return block('control_if', { CONDITION: c }, { subs: { SUBSTACK: then } });
      this.i++;
      const other = this.word('if') ? [this.statement()] : this.body();
      return block('control_if_else', { CONDITION: c }, { subs: { SUBSTACK: then, SUBSTACK2: other } });
    }
    if (w === 'while') { this.eat('('); const c = this.expr(); this.eat(')'); return block('control_repeat_until', { CONDITION: not(c) }, { subs: { SUBSTACK: this.body() } }); }
    if (w === 'repeat') { this.eat('('); const n = this.expr(); this.eat(')'); return block('control_repeat', { TIMES: n }, { subs: { SUBSTACK: this.body() } }); }
    if (w === 'forever') return block('control_forever', {}, { subs: { SUBSTACK: this.body() } });
    if (this.is('(')) {
      const listFirst = ['push', 'removeFirst', 'empty'].includes(w);
      const args = this.args(listFirst);
      this.eat(';');
      if (this.scope.procs.has(w)) return { kind: 'call', name: w, args };
      if (!CALLS[w]) this.fail(`unknown command ${w}`);
      return CALLS[w](...args);
    }
    if (this.maybe('[')) {
      const i = this.expr(); this.eat(']'); this.eat('=');
      const v = this.expr(); this.eat(';');
      return block('data_replaceitemoflist', { INDEX: i, ITEM: v }, { list: w });
    }
    const op = this.tok.t; this.i++;
    const v = this.expr(); this.eat(';');
    if (!this.scope.has(w)) this.fail(`unknown variable ${w}`);
    if (op === '=') return block('data_setvariableto', { VALUE: v }, { variable: w });
    if (op === '+=') return block('data_changevariableby', { VALUE: v }, { variable: w });
    if (op === '-=') return block('data_changevariableby', { VALUE: v.kind === 'num' ? num(-v.v) : BINARY['-'](num(0), v) }, { variable: w });
    if (op === '*=') return block('data_setvariableto', { VALUE: BINARY['*']({ kind: 'var', v: w }, v) }, { variable: w });
    this.fail('expected an assignment');
  }
  args(listFirst = false) {
    this.eat('(');
    const out = [];
    while (!this.maybe(')')) { out.push(listFirst && !out.length ? this.eat('id') : this.expr()); this.maybe(','); }
    return out;
  }
  expr(level = 0) {
    if (level === LEVELS.length) return this.unary();
    let a = this.expr(level + 1);
    while (LEVELS[level].includes(this.tok.t)) { const op = this.tok.t; this.i++; a = BINARY[op](a, this.expr(level + 1)); }
    return a;
  }
  unary() {
    if (this.maybe('!')) return not(this.unary());
    if (this.maybe('-')) { const v = this.unary(); return v.kind === 'num' ? num(-v.v) : BINARY['-'](num(0), v); }
    if (this.maybe('(')) { const e = this.expr(); this.eat(')'); return e; }
    if (this.is('num')) return num(this.toks[this.i++].v);
    if (this.is('str')) return str(this.toks[this.i++].v);
    const name = this.eat('id');
    if (this.is('(')) { if (!REPORTERS[name]) this.fail(`unknown function ${name}`); return REPORTERS[name](...this.args()); }
    if (this.maybe('[')) { const i = this.expr(); this.eat(']'); return block('data_itemoflist', { INDEX: i }, { list: name }); }
    if (this.maybe('.')) { this.eat('id'); return block('data_lengthoflist', {}, { list: name }); }
    if (this.params?.includes(name)) return block('argument_reporter_string_number', {}, { fields: { VALUE: [name, null] } });
    if (this.scope.has(name)) return { kind: 'var', v: name };
    if (VALUES[name]) return VALUES[name];
    this.fail(`unknown name ${name}`);
  }
}

const NUMERIC = /^(NUM\d?|X|Y|DIRECTION|SIZE|TIMES|FROM|TO|DURATION|VOLUME|VALUE)$/;

/** Compiles one sprite. `globals` and `globalLists` are shared by all sprites. */
export function compile(sprite, src, shared) {
  const scope = {
    globals: shared.globals, lists: shared.lists, locals: new Set(), procs: new Map(),
    has(n) { return this.locals.has(n) || this.globals.has(n); },
  };
  for (const [, name, params] of src.matchAll(/\bdef (\w+)\(([^)]*)\)/g)) scope.procs.set(name, params.split(',').map(p => p.trim()).filter(Boolean));
  const hats = new Parser(src, scope).program();
  const blocks = {};
  let n = 0;
  const newId = () => `${sprite}-${++n}`;
  const varId = v => (scope.locals.has(v) ? `${sprite}:${v}` : `g:${v}`);

  const input = (name, e, parent) => {
    const lit = e.kind === 'num' ? String(e.v) : e.kind === 'str' ? e.v : '';
    const shadow = [NUMERIC.test(name) && e.kind !== 'str' ? 4 : 10, lit];
    if (e.kind === 'num' || e.kind === 'str') return [1, shadow];
    if (e.kind === 'var') return [3, [12, e.v, varId(e.v)], [10, '']];
    if (e.kind === 'menu') {
      const id = newId(), plain = e.value.kind === 'str';
      blocks[id] = { opcode: e.op, next: null, parent, inputs: {}, fields: { [e.field]: [plain ? e.value.v : e.op === 'sensing_keyoptions' ? 'space' : '', null] }, shadow: true, topLevel: false };
      return plain ? [1, id] : [3, e.value.kind === 'var' ? [12, e.value.v, varId(e.value.v)] : emit(e.value, parent), id];
    }
    const id = emit(e, parent);
    return e.bool && /^(CONDITION|OPERAND)$/.test(name) ? [2, id] : e.bool && name.startsWith('OPERAND') && blocks[parent].opcode.match(/and|or$/) ? [2, id] : [3, id, [10, '']];
  };
  function emit(b, parent) {
    const id = newId();
    if (b.kind === 'call') {
      const params = scope.procs.get(b.name);
      if (b.args.length !== params.length) throw new Error(`${sprite}: ${b.name} takes ${params.length} arguments`);
      const out = blocks[id] = { opcode: 'procedures_call', next: null, parent, inputs: {}, fields: {}, shadow: false, topLevel: false,
        mutation: { tagName: 'mutation', children: [], proccode: b.name + ' %s'.repeat(params.length), argumentids: JSON.stringify(params.map(p => `${b.name}.${p}`)), warp: 'true' } };
      params.forEach((p, i) => { out.inputs[`${b.name}.${p}`] = input('ARG', b.args[i], id); });
      return id;
    }
    const out = blocks[id] = { opcode: b.op, next: null, parent, inputs: {}, fields: { ...b.fields }, shadow: false, topLevel: false };
    if (b.op === 'control_create_clone_of' || b.op === 'control_delete_this_clone') out.mutation = undefined;
    if (b.variable) out.fields.VARIABLE = [b.variable, varId(b.variable)];
    if (b.list) { if (!scope.lists.has(b.list)) throw new Error(`${sprite}: unknown list ${b.list}`); out.fields.LIST = [b.list, `l:${b.list}`]; }
    for (const [k, e] of Object.entries(b.inputs)) out.inputs[k] = input(k, e, id);
    for (const [k, body] of Object.entries(b.subs ?? {})) if (body.length) out.inputs[k] = [2, stack(body, id)];
    return id;
  }
  function stack(list, parent) {
    let first = null, prev = parent;
    for (const s of list) {
      const id = emit(s, prev);
      if (first === null) first = id; else blocks[prev].next = id;
      prev = id;
    }
    return first;
  }
  let y = 0;
  for (const h of hats) {
    let hat;
    if (h.def) {
      hat = newId();
      const proto = newId(), ids = h.params.map(p => `${h.def}.${p}`);
      blocks[hat] = { opcode: 'procedures_definition', next: null, parent: null, inputs: { custom_block: [1, proto] }, fields: {}, shadow: false, topLevel: true };
      blocks[proto] = { opcode: 'procedures_prototype', next: null, parent: hat, inputs: {}, fields: {}, shadow: true, topLevel: false,
        mutation: { tagName: 'mutation', children: [], proccode: h.def + ' %s'.repeat(ids.length), argumentids: JSON.stringify(ids), argumentnames: JSON.stringify(h.params), argumentdefaults: JSON.stringify(ids.map(() => '')), warp: 'true' } };
      h.params.forEach((p, i) => {
        const a = newId();
        blocks[a] = { opcode: 'argument_reporter_string_number', next: null, parent: proto, inputs: {}, fields: { VALUE: [p, null] }, shadow: true, topLevel: false };
        blocks[proto].inputs[ids[i]] = [1, a];
      });
    } else {
      hat = emit(h.hat, null);
      blocks[hat].topLevel = true;
    }
    Object.assign(blocks[hat], { x: 40, y: y += 400 });
    const first = stack(h.body, hat);
    if (first) blocks[hat].next = first;
  }
  return { blocks, variables: Object.fromEntries([...scope.locals].map(v => [`${sprite}:${v}`, [v, 0]])) };
}

export const asset = (name, data, ext, extra = {}) => {
  const md5 = createHash('md5').update(data).digest('hex');
  return { file: `${md5}.${ext}`, data: Buffer.from(data), entry: { name, assetId: md5, dataFormat: ext, md5ext: `${md5}.${ext}`, ...extra } };
};
