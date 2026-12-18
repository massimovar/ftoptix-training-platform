const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { normalize, search, withTags, route } = require('../../../course/authoring/site/assets/course.js');

const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../../../course/website/assets/course-data.js'), 'utf8'), sandbox);
const COURSE = sandbox.window.COURSE_DATA;
const first = query => search(COURSE, query)[0].chapter.id;
const chapter = (id, title, tags, topics) => ({ id, number: Number(id.slice(2)), title, tags, context: 'Data exchange', tier: 'T2 Developer', topics });

test('OPC UA variants and accents normalize without losing C# or .NET', () => {
  assert.equal(normalize('OPC-UA'), normalize('OPC UA'));
  assert.equal(normalize('OPCUA'), normalize('OPC UA'));
  assert.equal(normalize('C# .NET café'), 'c# .net cafe');
});
test('chapter title and tags outrank topic-only matches', () => {
  const topicOnly = chapter('ch01', 'Logging', [], [{ title: 'Certificate errors', text: '', href: 'a' }]);
  const tagged = chapter('ch02', 'Trust', ['Certificate'], []);
  const titled = chapter('ch03', 'Certificate exchange', [], []);
  assert.deepEqual(search([topicOnly, tagged, titled], 'certif').map(result => result.chapter.id), ['ch03', 'ch02', 'ch01']);
  assert.deepEqual(search([topicOnly], 'certif')[0].topics.map(topic => topic.href), ['a']);
});
test('multiword queries can match different fields; empty and unknown return no results', () => {
  const match = chapter('ch04', 'Client', ['OPC-UA'], [{ title: 'Uses certificates', text: '', href: 'b' }]);
  assert.equal(search([match], 'opcua certif').length, 1);
  assert.deepEqual(search([match], '   '), []);
  assert.deepEqual(search([match], 'unfindable'), []);
  assert.deepEqual(search([match], '[]('), []);
});
test('tag filter keeps only chapters carrying every selected tag', () => {
  const chapters = [chapter('ch01', 'A', ['MQTT', 'Cloud'], []), chapter('ch02', 'B', ['MQTT'], []), chapter('ch03', 'C', ['Cloud'], [])];
  assert.deepEqual(withTags(chapters, ['MQTT']).map(item => item.id), ['ch01', 'ch02']);
  assert.deepEqual(withTags(chapters, ['MQTT', 'Cloud']).map(item => item.id), ['ch01']);
  assert.deepEqual(withTags(chapters, []).map(item => item.id), ['ch01', 'ch02', 'ch03']);
});
test('course search finds chapters from metadata, never slide bodies', () => {
  assert.equal(first('entitlements'), 'ch05');
  assert.equal(first('mqtt'), 'ch37');
  assert.deepEqual(search(COURSE, 'opc-ua').map(result => result.chapter.id), search(COURSE, 'OPC UA').map(result => result.chapter.id));
  assert.ok(search(COURSE, 'C#').length > 0);
  for (const entry of COURSE) for (const topic of entry.topics) assert.deepEqual(Object.keys(topic).sort(), ['href', 'id', 'text', 'title']);
});
test('routes preserve valid deep links and reject malformed/unknown fragments', () => {
  const ids = ['ch08-t01-s01', 'ch08-t01-s02'];
  assert.equal(route(ids, ''), 0);
  assert.equal(route(ids, '#ch08-t01-s02'), 1);
  assert.equal(route(ids, '#missing'), -1);
  assert.equal(route(ids, '#%FF'), -1);
});
