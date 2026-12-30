# Translating the readings

Languages: Turkish (`tr`), Russian (`ru`), Simplified Chinese (`zh`).
English is the source. Readers are app users reading their own chart, their
pet's chart or a reading: the text must read as if it had been **written** in
the target language by a skilled astrology writer, never as a translation.

## Files

- Source skeletons: `locales/en/<module>.<TABLE>.json` (generated, do not edit).
- Write: `locales/<lang>/<module>.<TABLE>.json` with **exactly the same tree**:
  same keys (never translate keys), same list lengths, every string leaf
  translated. Valid UTF-8 JSON, `ensure_ascii=False`.
- Check: `cd backend && venv/bin/python scripts/i18n_extract.py --check`
  must show `ok missing=0 extra=0 placeholder=0` for your files.

## Rules

1. **Glossary is binding.** Planet, sign, aspect, element, modality, house and
   feature names come from `locales/names.json`. Do not invent alternatives.
2. **Keep placeholders** like `{seal_name}` exactly, and don't add any.
3. **Address the reader informally and warmly:** TR "sen", RU "ты", ZH "你".
   Where the English addresses a pet owner about the pet, keep that.
4. **Meaning over words.** Rephrase freely so it sounds native; keep every
   idea, image and nuance; don't add new claims; keep roughly the same length.
5. **Tone:** consciousness-aware, growth-oriented, poetic but clear — never
   fatalistic. Keep the em-dash rhythm where it reads naturally; Chinese uses
   full-width punctuation（，。：；！？“”——）.
6. **Keywords / traits** (single-word tags): translate as natural single
   words or short phrases, lower-case in TR/RU (unless a proper noun).
   `MEANINGS[*].keyword` in Sabian is UPPER-CASE in English: keep it upper
   case in TR/RU; plain characters in ZH.
7. **Titles** like "Sun in Aries" → TR "Koç Burcunda Güneş", RU "Солнце в Овне",
   ZH "太阳落白羊座"; "Moon in the 4th House" → TR "4. Evde Ay",
   RU "Луна в 4-м доме", ZH "月亮落第4宫". Use correct grammatical case in RU
   (в Овне, в Тельце, в Близнецах, в Раке, во Льве, в Деве, в Весах, в Скорпионе,
   в Стрельце, в Козероге, в Водолее, в Рыбах) and correct Turkish suffixes
   (Koç'ta / Boğa'da… or "… Burcunda" form — pick "Burcunda" consistently).
8. Proper nouns (Egyptian decan names, Mayan day names, breed names) stay as
   they are, transliterated in RU/ZH only if the English text is a proper
   noun that has a well-known local form (e.g. Siamese → сиамская кошка / 暹罗猫).
9. Sabian symbols are image descriptions ("A woman rises out of water, a seal
   rises and embraces her"): translate the image literally and beautifully.

Work file by file; for large files write the JSON with a small Python script in
chunks rather than one huge edit, and run the check after each file.
