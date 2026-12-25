# The measurements

```sh
python bench/snap.py                    # screens of the sites in sites.py, with the text of each page -> data/web_dev, data/web_test
python bench/funsd.py FUNSD/testing_data    # scanned forms, from guillaumejaume.github.io/FUNSD
pip install indra-ocr rapidocr onnxruntime  # and Tesseract 5
python bench/run_all.py web_test,funsd inkworm,indra,ppocr,tesseract,tesseract2x
python bench/spread.py                  # intervals
```

Run them from the top folder. `results.json` and `spread.txt` are the results in the README. Websites change, so a new set of
screens will give somewhat different numbers. The screens themselves are other people's pages and are not included.

How a page is scored (`score.py`): for every line of the page's own text, the words an engine put there are joined and compared.

- *Characters wrong*: edits needed to turn them into the true line, divided by its length, over all lines. A missing line counts in full.
- *Lines perfect*: lines with no edit at all.
- *Words found*: words of the page that the engine also has, anywhere on the screen.
- *Words right*: words of the engine that are also in the page. Text inside images is not in the page's text, so it counts against every engine.

Curly and straight quotes count as the same, and so do dashes of different lengths. Lines smaller than 8 pixels, covered or cut off are left out. The engines that
return lines rather than words had their word positions estimated from the line, which can cost them a little.
Indra was told that the pages are upright. PP-OCRv6 ran at up to 4,000 pixels a side, without which it shrinks large screens.
