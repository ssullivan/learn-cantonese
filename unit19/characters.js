/* Unit 19: match an animal's picture and spoken name to its characters. */
(function () {
  const { el: $, imgSrc, pick, shuffle, speech, tagZh } = Canto;
  const animals = [...window.VOCAB.animals, ...window.VOCAB.pets];

  const round = choices => (stage, ctx) => {
    const animal = ctx.draw(animals);
    const wrong = pick(animals.filter(e => e !== animal), choices - 1);
    const options = shuffle([animal, ...wrong]);
    const say = () => ctx.play(animal);
    const img = $('img', 'prompt-pic');
    img.src = imgSrc(animal);
    img.alt = animal.english;
    ctx.answer = Game.answerText(animal);
    stage.replaceChildren(
      speech('聽', tagZh('點寫？ How is it written?'), say),
      img,
      Game.choose(ctx, animal, options, e => tagZh(e.hanzi), 'choice-grid words')
    );
    return say();
  };

  Game.init({
    root: document.getElementById('game'),
    key: 'u19-characters',
    intro: 'Tap the characters for the animal you see and hear. Tap Again to hear its name again.',
    levels: [
      { id: 'pair', name: 'Getting started', blurb: 'Choose between two names.', rounds: 8, time: 0, round: round(2) },
      { id: 'four', name: 'Know your animals', blurb: 'Pick one of four names. Take your time.', rounds: 8, time: 0, round: round(4) },
      { id: 'quick', name: 'Quick recognition', blurb: 'Pick one of four names in 10 seconds.', rounds: 8, time: 10, round: round(4) },
    ],
  });
})();
