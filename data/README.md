# Data

No source data is included in this repository.

## 1QIsa-a binarized images and features (University of Groningen)

Popović, Dhali & Schomaker, "1QIsaa data collection (binarized images, feature files, and plotting scripts)", ERC project *The Hands that Wrote the Bible* (grant 640497). © University of Groningen, 2021. Research use only; the licence asks recipients not to pass the data to third parties, so obtain your own copy from the provider.

Cite: Popović, M., Dhali, M. A., & Schomaker, L. (2020). Artificial intelligence based writer identification generates new evidence for the unknown scribes of the Dead Sea Scrolls exemplified by the Great Isaiah Scroll (1QIsaa). arXiv:2010.14476.

Expected local layout: `data/1QIsaa-data/{images,features,plot}`.

Download: Zenodo, doi:[10.5281/zenodo.4469996](https://doi.org/10.5281/zenodo.4469996) (v1.0, `1QIsaa-data.tar.gz`). Reuse terms for images shown in figures are being confirmed with the dataset authors.

## Full-scroll photograph (Wikimedia Commons)

Cite: Wikimedia Commons. File:Great Isaiah Scroll.jpg. https://commons.wikimedia.org/wiki/File:Great_Isaiah_Scroll.jpg. Downloaded 5 October 2026.

Download the exact file used:

```bash
curl -L -o Great_Isaiah_Scroll.jpg https://upload.wikimedia.org/wikipedia/commons/3/31/Great_Isaiah_Scroll.jpg
sha256sum Great_Isaiah_Scroll.jpg
# expected: 093dee0b11bfff857edd495d7ba702ea168b81cc6d5de409dee614d01041d0a2
```

If the hash differs, the file on Commons has changed since 5 October 2026; take the matching version from the file's history on its Commons page. `pipeline/scroll.py` reads this file (edit the path in its `__main__` block). Each run's `README.md` and `config.json` record the source and SHA-256 it used.
