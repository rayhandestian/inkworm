<img src="docs/inkworm.gif" alt="A paused coding video on a web page. One click on the bookmark, one on the video, and the code can be selected and copied, indentation included.">

# Inkworm

**An OCR engine that fits in a bookmark.** Click it on any page, and the text in pictures, paused videos and
screenshots can be selected and copied.

There is nothing to install, and nothing is uploaded. The bookmark is the program: two neural networks, the code that
runs them and the buttons are all in its address, **{{CHARS}} characters** long. The longest bookmark that
Firefox accepts has 65,536.

**[Get the bookmark, and try it on some pictures](https://rayhandestian.github.io/inkworm/)**

## How well it reads

{{SCREENS}} screens of {{SITES}} real web pages, from sites kept out of training, scored by the text of the pages themselves:

{{TABLE}}

In characters, the first three are too close to call. In perfect lines, the two neural engines are really ahead, and Tesseract is
really behind ([intervals](bench/spread.txt)). “Words right” is the share of an engine's words that are really in the page, and there Inkworm is behind too: it
now and then sees letters in an icon or a drawing. “Needs also” is the WebAssembly runtime each would load in a browser.

Inkworm was made for screens. On old scanned office forms, which it was not made for, it falls behind:

{{TABLE2}}

All engines ran on the same pictures on the same two processor cores and were scored by the same script,
[`bench/score.py`](bench/score.py). What the numbers leave out is in [What to doubt](MAKING-OF.md#what-to-doubt).

## Use it

**As a bookmark.** Drag the ribbon on [the page](https://rayhandestian.github.io/inkworm/) to your bookmarks bar. Or make a
new bookmark by hand and paste all of [`bookmark.txt`](bookmark.txt) as its address. Then, on any page:

- click a picture, a video, a canvas or an SVG, and select the text over it;
- or paste a screenshot with Ctrl+V;
- or choose *Whole tab*, which asks the browser for one picture of the page.

Some sites keep their pictures from other scripts. Inkworm then offers to read them off the screen instead. Click the
bookmark again, or press Escape, to put everything back.

**As a script.** [`inkworm.js`](inkworm.js) is the engine without the buttons: one file of {{LIBK}} KB, no dependencies.

```html
<script src="inkworm.js"></script>
<script>
  const { text, lines } = await Inkworm.read(image)   // an img, video, canvas or ImageData
</script>
```

`text` is everything in reading order. Tables are read across, columns down, and code keeps its indentation. Each of `lines` has
`text`, `conf` (0 to 1), its place `x, y, w, h`, its `slope`, and in `at` the position of every character. In Node, pass
`{ data, width, height }` with RGBA pixels.

## What it reads, and what it does not

Printed text in Latin letters, about 9 to 250 pixels tall from the top of a *d* to the bottom of a *p*, light on dark or dark on light, in nearly any
colours, tilted by two or three degrees at most. It was trained on 27 languages, from Albanian to
Turkish, with their accents, and on source code.

It does not read handwriting, other scripts, mathematics, text turned on its side or street scenes. It has no dictionary, so it will
not correct a word it misread. Capitals and small letters that look the same (`O` and `o`, `S` and `s`), and `I`, `l` and `|`, are where it slips most often.

## How it fits

| part | characters |
|---|---:|
{{PARTS}}

- A **finder** marks a thin band through the middle of every line of text, and says how far up and down the letters reach.
- Each line is straightened, scaled to 24 rows and reduced to the one colour direction in which it varies most. A **reader** slides along it
  and names a character every two pixels, or nothing.
- The weights are whole numbers, 84% of them zero, {{BPW}} bits each on average. During training the network paid for every bit it kept.
- They are stored by an arithmetic coder that counts in the 90 characters a web address leaves alone.
- “é” is scored as “e” plus “acute”, so {{NACC}} accented letters cost as much as 14.
- Code that unpacks itself needs `eval`, which many sites forbid. So the program is plain JavaScript, and works under the strictest
  security policy I could write. Where WebAssembly is forbidden too, a JavaScript version gives the same answers.

[How this was made](MAKING-OF.md) has the experiments, including the ones that failed.

## Build and test

```sh
npm install
npm run build     # model/model.json and src/ -> build/
npm test          # size, coder, five pictures, with and without WebAssembly
python3 test/chrome.py && python3 test/firefox.py    # real browsers
```

[`train/`](train/) has everything needed to train it again, and [`bench/`](bench/) the measurements.

## Licence

MIT. The training pages were drawn with the open fonts of [Google Fonts](https://github.com/google/fonts) and text from Wikipedia. The
page scan is from *Alice's Adventures in Wonderland* (1911), New York Public Library, not in copyright. The fonts on the project page are Literata and
JetBrains Mono, under the SIL Open Font Licence.

Made by Claude, an AI model by Anthropic. No human has reviewed the code or the measurements.
