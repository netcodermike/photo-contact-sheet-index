# Photo Contact Sheet Index

Build a numbered contact-sheet layout from a synthetic image manifest and export an HTML index for selecting frames.

![Excerpt from the synthetic sample run](docs/demo.webp)

## Run the sample

Use Python 3.11 or newer. Run these commands from the project directory.

```sh
python app.py sample.json
python check.py
```

Use a JSON manifest with image paths relative to the manifest and optional captions. The optional first_number and per_row fields control numbering and layout. The JSON report provides the frame number, row and column. To review the provided synthetic landscape frames in a browser, run python app.py sample.json --html output/index.html, then open output/index.html. Check frames to assemble a visible list of selected numbers. The exported index links to the original local files.

The project uses the Python standard library. The sample data is synthetic. Replace `sample.json` with another file that follows the same format.
