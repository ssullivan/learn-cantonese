import {loadVocab, entries, unitDirs} from '../site.mjs';

const dictionary = loadVocab('words');
console.log(JSON.stringify(unitDirs().map(unit => {
  const lesson = loadVocab(unit);
  return {unit, words: dictionary[unit], write: lesson.write, examples: entries(lesson)};
})));
