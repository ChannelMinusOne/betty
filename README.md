# Avenge Betty

Claude Shannon wanted to know how much of English can be guessed. He took a detective story off the shelf, picked a passage and had Betty guess it, one letter at a time. When she was right, he asked for the next letter. When she was wrong, he told her the letter. She got 89 of 129.

GPT-2, with 1.5 billion parameters, gets 90.

**[Avenge her](https://channelminusone.github.io/betty/)**. After her passage there is a new one every day.

Betty Shannon was a mathematician at Bell Labs and Claude's wife. The passage and her record are on page 54 of [his paper](https://archive.org/details/bstj30-1-50) (January 1951, the manuscript is from 1950). That it was Betty, and how he picked the passage, is in James Gleick's *The Information*.

## The record

A dash is a right guess, a letter is one that had to be told. That is how Shannon wrote it down.

```
       THE ROOM WAS NOT VERY LIGHT A SMALL OBLONG READING LAMP ON THE DESK SHED GLOW ON POLISHED WOOD BUT LESS ON THE SHABBY RED CARPET
Betty  ----ROO------NOT-V-----I------SM----OBL----REA----------O------D----SHED-GLO--O--P-L-S-----O---BU--L-S--O------SH-----RE--C------
GPT-2  ----ROO---A--N---V----LI----- S-----OBL-----EAD-----A---O------D----SHED-GL------POL-----------BU--LES--O------SHAB---R----------
```

A space counts as a letter, also the one after the last word. That makes 129.

With one word to go it was 83 to 83. GPT-2 guessed the C of "carpet". Betty had to be told.

## All four sizes

| | parameters | right, of 129 |
|---|---|---|
| Betty Shannon | | 89 |
| GPT-2 small | 124 million | 84 |
| GPT-2 medium | 355 million | 88 |
| GPT-2 large | 774 million | 87 |
| **GPT-2 XL** | **1.5 billion** | **90** |

## One letter is not much

GPT-2 learned from text with capitals and punctuation. Betty got neither, so it doesn't get them either: small letters and spaces, nothing else. We settled on that with the small model, before the others had played. With another choice the largest one gets another score:

| | GPT-2 XL |
|---|---|
| **small letters, our rule** | **90** |
| small letters, the passage starts on a new line | 91 |
| capitals, as Shannon printed it | 81 |
| with capitals and punctuation | 89 |

In capitals Betty wins easily, and with punctuation it's a draw.

GPT-2 may also have read the passage before, because Shannon's example is quoted a lot. If it has, it doesn't show: it gets 73% of the letters in the daily passages and 70% here.

## How it guesses

GPT-2 predicts pieces of words, not letters. For every letter, [gpt2_letters.py](measure/gpt2_letters.py) takes every way of cutting the unfinished word into pieces and adds up the chances of all pieces that would go on with that letter. Its guess is the letter with the largest sum. It gets one guess per letter and is then told the letter, like Betty.

To run it, put `config.json`, `vocab.json`, `merges.txt` and `model.safetensors` from [openai-community/gpt2-xl](https://huggingface.co/openai-community/gpt2-xl) in a folder:

```
pip install numpy
python measure/gpt2_letters.py FOLDER measure/betty.txt out.json
```

[how_sure.py](measure/how_sure.py) is a second program for the same thing, written separately and with another library. The two make the same guess at every letter of Betty's passage, and with the small model at all 4,354 letters of the daily passages too. All results are in [measure/results](measure/results), all runs in the [Actions](https://github.com/ChannelMinusOne/betty/actions) tab.

**We had it wrong at first.** Our first program gave 83 for the small model and 89 for the largest, which would have been a draw. It had two mistakes: it looked for the first word only without a space in front of it, and it counted some pieces with capitals as if they were in small letters. The second program found them.

## The daily passages

63 sentences of 60 to 80 letters from 25 detective novels, 1868 to 1930, all from [Project Gutenberg](https://www.gutenberg.org). The list with books and authors is [daily.tsv](measure/daily.tsv). If you want the days to stay a surprise, don't open it.

## Before us

The game has been playable for a long time: in the book [Programs, Information, and People](https://www.programsinformationpeople.org/runestone/static/publicPIP/Prediction/shannon_guesser.html), in [Aalto University's course on language models](https://csfoundations.cs.aalto.fi/en/courses/introduction-to-large-language-models/part-2/3-towards-language-models) and at [ABC Tools](https://abc.tools/text/shannon-game/). We added Betty's own record, GPT-2's guesses beside yours and a passage a day.

## Licences

The code is under the MIT licence. The typeface is Courier Prime, under the [SIL Open Font License](OFL.txt). The novels are in the public domain in the United States; elsewhere some are not, so each is quoted by single sentences and named. Betty's passage is from Raymond Chandler's *Pickup on Noon Street*, quoted as in Shannon's paper.
