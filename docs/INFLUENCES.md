# Influences

Read this when choosing a concept (step 2 in `CLAUDE.md`). It is a **starting set, not a list of who
counts**. For every topic, also look for whoever explains *that* topic best, in any medium, and add
them here if they teach something new.

Take principles, never surfaces: no channel's characters, layouts, catchphrases or music. If a viewer
would say "this is a copy of X", start again.

Linked statements were checked against the source. Descriptions of channels without a link are general
knowledge about their work; check them before relying on a detail.

## Approaches

Twelve ways to explain something. The topic decides, not habit. Most good videos have one as the
backbone and borrow a moment from another.

### Build the intuition

*3Blue1Brown, Welch Labs, Reducible, ScienceClic, Mathologer.* For maths, algorithms and laws of
nature. Start from a case small enough to hold in your head, transform it until the general rule is
visible, and let notation arrive last. 3Blue1Brown is
["focused on explaining math visually"](https://www.3blue1brown.com/about), with the aim of making more
people love it. The viewer should feel they could have invented the idea.
**Trap:** pretty transformations nobody could predict or explain.

### Run the simulation

*Primer, Sebastian Lague, Nicky Case.* For evolution, markets, epidemics, traffic, opinion: simple parts
whose crowd behaves surprisingly. Show one agent's rules, then a few, then hundreds; let the viewer
guess before the result appears; then change one rule and run it again.
**Here:** really simulate it with NumPy and a fixed seed, then draw the recorded states.
**Trap:** faking the outcome, or a sandbox without a guide. An explanation has to
[hold up its end of the conversation](https://worrydream.com/ExplorableExplanations/).

### Open it up

*Branch Education, Animagraffs, Jared Owen.* For machines, chips, buildings, bodies. Begin with the
familiar outside, then take it apart in the order that raises and answers questions, always keeping
the whole in view as a reference. Every part is there because something fails without it: show that.
**Here:** Blender cutaways, or a drawn cross-section when the mechanism is flat.
**Trap:** a parts catalogue.

### Do the experiment

*Steve Mould, Practical Engineering, SmarterEveryDay, Veritasium.* For physical effects that intuition
gets wrong. Practical Engineering is built around
[homebuilt demonstrations](https://practical.engineering/about); Steve Mould flattens things into
see-through slices so that the hidden part becomes visible. Ask for a prediction, run it, slow it
down, look inside, run it again.
**Here:** we cannot film, so compute the physics and animate the slice. Never present a simulation as
footage.
**Trap:** spectacle without the "why".

### Follow one thing

*Kurzgesagt, It's Okay To Be Smart, Wendover Productions.* For processes and systems: one photon leaving
the Sun, one parcel, one blood cell, one packet of data. A single traveller turns a diagram into a
journey, and gives every stage a reason to appear.
**Trap:** a cute mascot that does nothing the explanation needs.

### Chase the mystery

*Veritasium, LEMMiNO, Vsauce.* For discoveries, disputes and open questions. Withhold the answer
honestly, follow the evidence in the order people met it, include the wrong turns. The viewer learns
how we know, not only what we know.
**Trap:** false suspense, or presenting an open question as settled.

### Travel through scale

*Powers of Ten (Charles and Ray Eames), Cosmic View, Kurzgesagt.* For sizes and times beyond experience.
Powers of Ten grows its picture
[tenfold every ten seconds](https://science.nasa.gov/image-article/apod-2022-december-4-video-powers-of-ten/)
and never cuts. Steady steps and unbroken motion are what make the numbers felt.
**Trap:** one leap from "small" to "huge". Critics also note that a smooth zoom hides how violent
exponential growth is, so mark the steps.

### Read the map

*Johnny Harris, Vox Borders, RealLifeLore, Historia Civilis.* For history, borders, trade, climate, war.
Put the question on the terrain and let geography answer it. Historia Civilis tells whole battles
with plain colored squares: clarity does not need detail.
**Here:** [Natural Earth](https://www.naturalearthdata.com/) outlines are public domain; load the GeoJSON
from the video's `assets/`.
**Trap:** arrows flying about while the narration does the work.

### Let the data move

*Hans Rosling and Gapminder, The Pudding, Vox.* For change over time and comparison. Teach the axes,
say what to watch, *then* press play. A
[controlled study](https://faculty.cc.gatech.edu/~stasko/papers/infovis08-anim.pdf) found animated
trends the fastest and most enjoyable way to present data, yet the source of many reading errors, and
small static charts more accurate. So keep the axes still, follow one or two marks, leave traces, and
end on a picture that can be read at rest.
**Trap:** animated axes and forty moving bubbles.

### Take the work apart

*Every Frame a Painting, Vox Earworm, Nerdwriter, Adam Neely, NativLang.* For music, film, art, language and
design. Let people experience the thing whole, isolate one layer, repeat it until they notice what
they missed, then play it whole again. Earworm gives each piece its own visual notation, such as
[rap laid out on a grid, with dots on the accents](https://www.schoolofmotion.com/blog/estelle-caswell-vox-podcast).
**Here:** synthesize the sounds or use openly licensed work.
**Trap:** describing what the viewer could be hearing or seeing.

### Tell a fable

*TED-Ed, The School of Life, CGP Grey.* For ethics, philosophy, psychology, and ideas people already
have opinions about. A story with its own logic lets a viewer accept the principle before
recognizing where it applies.
**Trap:** a moral announced instead of discovered, or an analogy stretched past where it holds.

### Argue from the rules

*CGP Grey, PolyMatter, Nicky Case.* For voting, law, money, power, games. State a few rules everyone
accepts and follow them, step by step, to a place nobody expected. Keep the pieces simple and
consistent, almost like a board game.
**Trap:** hiding the assumption that does all the work.

## What research says

- **Being clear is not enough.** Derek Muller, now of Veritasium, tested physics videos for his PhD.
  Students called a clear explanation "easy to understand", scored about 6 of 26 before *and* after,
  and grew more confident in their wrong ideas. A version that acted out the misconception first
  [roughly doubled the score](https://thejournal.com/articles/2015/05/05/watching-videos-does-not-necessarily-lead-to-learning.aspx).
- **Cut, point, and match.** In
  [Richard Mayer's work](https://www.cambridge.org/core/books/cambridge-handbook-of-multimedia-learning/principles-for-reducing-extraneous-processing-in-multimedia-learning/F29A19FCD34C542806F736E0661C05F5)
  people learn more when interesting extras are removed, the essential part is highlighted, labels
  sit next to what they name, and words and pictures arrive together.
- **A friendly voice wins.** People learn better from
  [conversational language](https://services.dartmouth.edu/TDClient/1806/Portal/KB/PrintArticle?ID=171655)
  and from a voice that sounds human.
- **Text that repeats the narration adds load.** Captions are the exception we choose, for access and for
  watching without sound. That is why nothing else on screen should repeat the voice.

## How the makers describe their craft

- Nicky Case: [make them love the question](https://blog.ncase.me/how-i-make-an-explorable-explanation/)
  before you answer it. [Show, *then* tell](https://ncase.me/StanfordTalk/transcript.html), with pictures,
  examples and analogies. Link points with "but" and "therefore". Write a draft, then cut 10%.
- Kurzgesagt: [about a dozen drafts](https://kurzgesagt.org/youtube/) per script, experts consulted, a public
  source sheet, and the voiceover sets the timing for the animators.
- TED-Ed works with different animators, so lessons differ in material as well as style: one has
  [characters made of yarn](https://www.ted.com/blog/10-adorable-animated-characters-from-the-first-year-of-ted-ed/).
- Every Frame a Painting took its structure from
  [Orson Welles's *F for Fake*](https://en.wikipedia.org/wiki/Every_Frame_a_Painting): look outside the genre
  for form.
