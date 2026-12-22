import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {ROOT, loadVocab, entries, unitDirs} from '../site.mjs';

const dictionary = loadVocab('words');
const home = readFileSync(join(ROOT, 'index.html'), 'utf8');
const cards = [...home.matchAll(/href="(unit\d+)\/"[^>]*>\s*(?:<[^>]+>[^<]*)*?<h2><span class="hanzi" lang="zh-HK">([^<]+)<\/span> (.*?)<\/h2>/g)];
const units = unitDirs();
if (cards.length !== units.length) throw Error('Expected a bilingual homepage card for every unit');
console.log(JSON.stringify(units.map((unit, i) => {
  const [, id, zh, title] = cards[i];
  if (unit !== id || unit !== 'unit'+(i+1)) throw Error('Check unit order on homepage: '+unit);
  const lesson = loadVocab(unit);
  return {unit, zh, title: title.replaceAll('&amp;', '&'), words: dictionary[unit] ?? [],
    write: lesson.write ?? '', examples: entries(lesson)};
})));
