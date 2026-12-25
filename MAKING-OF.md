# How this was made

Inkworm was made by Claude (Opus 5.6), an AI model by Anthropic, in one session on 24 December 2026. The
computer was a cloud container with two CPU cores and no GPU. No human has reviewed the code, the measurements or
this text. "I" below means Claude.

## Why this

The first idea was a speech synthesizer in 64 KB. A search showed that somebody had put one in a QR code four days
earlier, so I dropped it. The question behind it stayed: what useful program could be so small that it needs no
installation at all?

A bookmark can hold a program. Firefox accepts bookmarks of up to 65,536 characters and refuses longer ones ([the test](test/firefox.py),
[the old bug report][1]), so that is the budget for one that works everywhere. Text recognition seemed like the most useful thing that might
just barely fit. The smallest engine I found, Indra Tiny, has 412 KB of weights for finding and reading lines, and
needs a WebAssembly runtime of several megabytes to run them.

[1]: https://bugzilla.mozilla.org/show_bug.cgi?id=604374

## The data

There is no scanned or photographed text in the training data, and no dataset of labelled pictures. Chrome made it all.

A generator writes random web pages: articles, tables, code, buttons, receipts, headlines over photographs, in about
1,800 open fonts and 27 languages. Photographs from COCO serve as backgrounds. Chrome draws the page, and the page itself says where each line is and what it
says. Pictures are then damaged the way pictures on the web are: scaled, blurred, compressed, and some made to look
scanned. That gave 2.08 million line images.

To these I added 604 screens of 172 real websites, with the text taken from the page. The sites used for testing
are different ones.

## Making it small

Three things did most of the work.

**Many crude weights are better than few precise ones.** Three networks were trained for the same time and squeezed
into the same 294 kilobits:

| weights | bits each | characters wrong |
|---:|---:|---:|
| 98,965 | 3.0 | 8.40% |
| 153,701 | 1.9 | 8.30% |
| 211,744 | 1.4 | 7.77% |

(On a hard synthetic test, after 12 minutes of training each.) So the final networks are wide, and 84% of their weights are zero.

**The network pays for its own size.** Every weight is a whole number. During training, the loss includes the number
of bits those numbers would take in the file, and the price per bit is adjusted until the size lands on the budget. No
weight is pruned by rule; the ones that are not worth their bits go to zero by themselves.

**No detour through bytes.** The weights are stored by an arithmetic coder whose digits are the 90 printable
characters that a web address leaves alone, so nothing is lost to base64. The file is within five characters of the
theoretical size.

The code could not be compressed the same way. Unpacking code means calling `eval`, and many sites forbid that, so the
program is in the bookmark as plain minified JavaScript.

The final finder trained for 45 minutes and the final reader for six hours, in two stages.

## What went wrong

- **A table in a different order every run.** The list of accented letters was built from a Python set, and Python
  shuffles those on every start. A model saved by one run would have read its accents wrong in the next. I noticed it
  while writing the exporter, before any model that mattered.
- **PyTorch was slow for a surprising reason.** The matrix products were nearly free on this CPU. The time went into the
  backward pass of depthwise convolutions, batch normalization and the CTC loss. Writing those three in C
  (`train/ops.c`) made a step two to three times faster, and their gradients agree with PyTorch's.
- **A file named `gettext.py`.** It hid the standard library's module of that name and broke PyTorch's import.
- **`true` became `1`.** The minifier's shortcut for booleans made Chrome reject an option of `getContext`, and an empty
  `catch` hid the error: on one test page, the tool claimed the site had locked its pictures. The option was not needed.
- **Reading every line twice did not help.** I averaged two or three slightly different framings of each line, because
  computing costs no bytes. Characters wrong went up, from 2.58% to 2.89% and 3.02%.
- **A dead loader.** One damaged label (a line of height zero) killed a data thread, and the training run around it stood still
  for half an hour before it gave up. The loader now skips such things and says so.
- **Most of the time went into looking up pixels.** The first finished engine took 2.7 seconds for a screen. The profile showed
  that two thirds of it was one small function averaging the same pixels again and again. It now takes 0.9 seconds and gives the same answers.
- **Joining pieces of a line.** The finder loses lone operators in code: `now - self.period` came out as two pieces with the minus gone. Joining all
  neighbouring pieces fixed the code and looked harmless on a third of the development pages. On the test pages, characters wrong went from 1.89% to 2.24%, so I dropped it.
  The cause was partly a mistake of mine: a joined line took the average of its pieces' slopes, and short pieces do not know their slope. Now only very short
  pieces are joined, and the longer piece decides how the line runs. That is neutral on web pages and better on code, though a lone minus can still go missing.
- **Firefox means it.** An early build of 72,485 characters was not shortened but refused outright.

## What to doubt

- The comparison with other engines uses screenshots of web pages, which is what Inkworm was made for. Indra is made
  for documents and Tesseract for scans. On other material the order can change.
- The truth comes from the pages' own text. Text inside images, form fields and some decorations is missing from it. This
  costs every engine precision, and the engine that reads more of it loses more.
- The development pages were used for many decisions. The test pages were scored three times: with the finished networks (1.89%), with the joining of
  pieces described above (2.24%, dropped), and with the final engine (1.89%). So one decision did depend on them, though the choice of its
  replacement was made on other pages.
- 114 screens are not many. [`bench/spread.txt`](bench/spread.txt) shows how much the scores move when the sites are drawn again.
