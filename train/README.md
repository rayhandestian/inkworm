# Training it again

This is the code that made the two networks, as it was used. It needs Python 3.12 or later, PyTorch, OpenCV,
Playwright, FreeType and fontTools, Chrome, and a processor with AVX-512 (`ops.c`; with AMX it is several times
faster). Everything runs from this folder.

```sh
gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o ops.so ops.c -lm && python fastops.py   # checks gradients

# material
git clone --depth 1 https://github.com/google/fonts gfonts && python fonts.py    # fonts.json
python fetch_text.py                       # Wikipedia in 27 languages, into text/
python getcode.py ~/src /usr/include       # any source code you have, into code/
#   photos/: a few hundred ordinary photographs, as backgrounds (I used 700 from COCO)

# pages drawn by Chrome, cut into lines
python gen.py 1 2200 data/train            # worker number, pages, folder; run one per core
MILD=1 python gen.py 5 750 data/train4     # less damage, commoner fonts
python web_screens.py && python webcrops.py   # screens of real sites
python gen.py 0 40 data/test test          # fonts and text that training never sees

# the finder (45 minutes on two cores), then the reader (200 + 165 minutes)
D="data='data/train,data/train2,data/train3,data/train4'"
python fit.py det finder 45 "cfg=dict(c1=8,c2=24,c3=64)" "$D" quant=1 lam=8e-4 std=1.6 kbit=34 freeze=.75
R="cfg=dict(c1=40,c2=64,c3=112,C=208,nt=5,kt=9)"
python fit.py rec reader1 200 "$R" "data='data/train,data/train2,data/train3'" "rep={'r90':3}" quant=1 lam=4e-4 std=1.1 kbit=250
python fit.py rec reader2 165 "$R" "$D" "rep={'r90':3,'data/train4':1}" "init='ck_reader1.pt'" quant=1 lam=1.6e-4 kbit=251 fast=1 lr=1.6e-3 warm=400 freeze=.8

python export.py ck_finder.pt ck_reader2.pt ../model/model.json
python verify.py ck_finder.pt ck_reader2.pt v.json && node ../src/verify.js ../model/model.json v.json
cd .. && npm run build
```

| file | what it does |
|---|---|
| `pages.py` | random web pages: layout, fonts, colours, text |
| `gt.js` | asks the browser where every line of text is |
| `shot.py`, `crops.py`, `gen.py` | screenshots, damage, line images |
| `net.py`, `ops.c`, `fastops.py` | the networks, and the slow parts of training in C |
| `quant.py` | whole-number weights that pay for their bits |
| `fit.py` | training, two processes, one thread each |
| `export.py` | a trained network as integers |

The first two batches of pages were made by slightly earlier versions of `pages.py`, and the text samples are whatever
was on the machine, so a new run will not give the same weights.
