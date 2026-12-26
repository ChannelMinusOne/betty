# Betty got 89

Claude Shannon wanted to know how much of English can be guessed. He took a detective story off the shelf, put his finger on a passage and had Betty guess it, one letter at a time. When she was right, he asked for the next letter. When she was wrong, he told her the letter. She got 89 of 129.

Betty Shannon was a mathematician at Bell Labs and Claude's wife. The passage and her record are on page 54 of [his paper](https://archive.org/details/bstj30-1-50) (1951, the manuscript is from 1950). That it was Betty, and how he picked the passage, is in James Gleick's *The Information*.

Language models are trained on the same game, with pieces of words in place of letters.

**[Play it](https://channelminusone.github.io/betty/)**: first Betty's passage, then a new one every day.

## The record

A dash is a right guess, a letter is one that had to be told. That is how Shannon wrote it down.

```
       THE ROOM WAS NOT VERY LIGHT A SMALL OBLONG READING LAMP ON THE DESK SHED GLOW ON POLISHED WOOD BUT LESS ON THE SHABBY RED CARPET
Betty  ----ROO------NOT-V-----I------SM----OBL----REA----------O------D----SHED-GLO--O--P-L-S-----O---BU--L-S--O------SH-----RE--C------
GPT-2  --- RO-------N---V----LI----- SM----OBL----READ----L----O------D----SHED-GLO- O--POLI-----W----BU--LES--O------SHAB---RE---------
```

A space counts as a letter, also the one after the last word. That makes 129.

TABLE

## How GPT-2 was asked

- It gets what you get: small letters and spaces, nothing else. It learned from text with capitals and punctuation, so this is not the kind of text it knows best.
- It predicts pieces of words. For every letter, [gpt2_letters.py](measure/gpt2_letters.py) adds up the chances of all the pieces that would go on with that letter, over every way of cutting the unfinished word. Its guess is the letter with the largest sum.
- It gets one guess per letter and is then told the letter, like Betty.
- It may have read the passage before, because Shannon's example is quoted a lot. If it did, it doesn't show.

To run it, put `config.json`, `vocab.json`, `merges.txt` and `model.safetensors` from [openai-community/gpt2](https://huggingface.co/openai-community/gpt2) in a folder:

```
pip install numpy
python measure/gpt2_letters.py FOLDER measure/betty.txt out.json
```

All our runs are in the [Actions](https://github.com/ChannelMinusOne/betty/actions) tab, the results in `measure/results`.

## The daily passages

63 sentences of 60 to 80 letters from 25 detective novels, 1868 to 1930, all from [Project Gutenberg](https://www.gutenberg.org). The list with books and authors is [daily.tsv](measure/daily.tsv). If you want the days to stay a surprise, don't open it.

## Before us

The game has been playable for a long time: in the book [Programs, Information, and People](https://www.programsinformationpeople.org/runestone/static/publicPIP/Prediction/shannon_guesser.html), in [Aalto University's course on language models](https://csfoundations.cs.aalto.fi/en/courses/introduction-to-large-language-models/part-2/3-towards-language-models) and at [ABC Tools](https://abc.tools/text/shannon-game/). We added Betty's own record, a model's record beside yours and a passage a day.

## Licences

The code is under the MIT licence. The typeface is Courier Prime, under the [SIL Open Font License](OFL.txt). The novels are in the public domain in the United States; elsewhere some are not, so each is quoted by single sentences and named. Betty's passage is from Raymond Chandler's *Pickup on Noon Street*, quoted as in Shannon's paper.
