---
license: mit
language: en
task_categories: [text-to-speech, automatic-speech-recognition]
size_categories: [n<1K]
tags: [numbers, synthetic-speech, scikit-learn]
---
# Spoken numbers from real data plots

206 recordings by an AI voice. Each text explains one picture about machine learning, and its
numbers are calculated by scikit-learn from real data. A second model wrote down what it heard.

**This is synthetic speech. No person speaks here.** Each sound file says so too, in a form that programs can
read (XMP, [`trainedAlgorithmicMedia`](https://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia)). The mark has no signature.

| Verdict | Recordings |
|---|---|
| PASS | 202 |
| RETRY | 4 |

| Field of life | Texts |
|---|---|
| medicine | 56 |
| handwriting | 39 |
| cars | 34 |
| weather | 25 |
| food | 21 |
| photos | 6 |
| economy | 5 |
| places | 5 |
| farming | 5 |
| sport | 4 |

## How it was made

- Run `hw3-voice-course-2-079365462d17` with the rules `course` (fingerprint `ed394d1c2a97`).
  One recording for each of the 200 pictures. A stopped run goes on without doing work twice.
- Estimated cost $0.18 on gpu-h100-sxm, Spot. 196 recordings come from earlier runs, which paid for them.
- Models: `hexgrad/Kokoro-82M@f3ff3571791e39611d31c381e3a41a3af07b4987`; `openai/whisper-small.en@e8727524f962ee844a7319d92be39ac1bd25655a`.

## What it cannot show

- The listener makes mistakes too. A `RETRY` says that voice and listener together lost a number. Who
  of them did it, only a person can hear. `labels.csv` has recordings for this, drawn by chance with
  seed 0. At most half of them come from the failed ones, so **do not** read an error rate
  for the whole set from it without weighting.
- Texts of the same topic are alike. Count topics and not recordings when you calculate an interval.
- One speech model and English only. The fields of life are not equal in size, see the table.

## Columns of `metadata.csv`

| Column | Meaning |
|---|---|
| file_name | the sound file, empty if there is none |
| slot | the name of the order: record, voice and way of writing |
| attempt | 1 is the first try, more are repairs |
| counts | yes: this try is the result of its slot |
| record | the picture that the text explains |
| topic | the method of scikit-learn |
| field | the field of life of the data |
| question | the question that the picture answers |
| voice | the voice of Kokoro; a is American, b is British, f is female, m is male |
| writing | figures: the voice got 91%; words: it got ninety-one percent |
| speed | 1 is normal |
| text | exactly what the voice got |
| sounds | the signs for the sounds that the voice was asked to say |
| heard | what the listener wrote down, it never saw the text |
| numbers | the numbers of the text, each one in words |
| numbers_right | for each number: 1 was heard, 0 was not |
| numbers_extra | numbers that were heard but are not in the text |
| word_errors | wrong, lost and added words for each word of the text |
| verdict | PASS, RETRY, UNCHECKED (nobody listened) or MISSING (no recording) |
| problems | why it is not good |
| seconds | length of the sound |
| level | loudness, root mean square |
| speak_s | seconds that the GPU needed to speak |
| listen_s | seconds that the GPU needed to listen |
| voice_model | the speech model and its exact version |
| listener | the listening model and its exact version |
| data | the real data behind the picture |
| page | the official example of scikit-learn for this method |
| sha256 | fingerprint of the sound as the Job made it, without the mark (`studio.mark.plain`) |
| ai_mark | what the finished file says about its origin, in the words of the IPTC |

## Where the data come from

- 120 harvests of barley in Minnesota, 1931 and 1932
- 1461 days in Seattle, 2012 to 2015
- 178 wines from one region of Italy
- 1797 digits, written by 13 people
- 20 men in a fitness club
- 3069 airports of the United States, without Alaska and the islands
- 392 cars from 1970 to 1982
- 398 cars from 1970 to 1982
- 406 cars from 1970 to 1982
- 442 patients with diabetes
- 442 patients with diabetes, mean for each BMI
- 560 monthly prices of 5 stocks, 2000 to 2010
- 569 breast tumors, University of Wisconsin
- 600 handwritten digits
- a photo by danielbuechele, CC BY 2.0
- a photo by vultilion, CC BY 2.0
- jobs in 15 industries of the United States, 2006 to 2015
- the first 600 of 1797 handwritten digits

The first ones are from `sklearn.datasets`, the cars, jobs, stocks, airports, harvests and the weather
from `vega_datasets`. Each line of `metadata.csv` names its data and the official example.

## Check it and cite it

`sha256sum -c checksums.txt` proves that no file has changed. Please cite this data set together with
scikit-learn (Pedregosa et al., JMLR 12, 2011) and the speech model Kokoro-82M (Apache 2.0).
