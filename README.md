# SequenceCheck

Find missing frames before you start a composite. SequenceCheck reads filenames and file sizes locally, so a render folder can be checked without loading the images or installing a codec.

## Quick start

Download the repository, unpack it and open a terminal in that folder. Requires Python 3.10 or newer. No third-party packages.

```sh
python3 sequencecheck.py "/path/to/render" --start 1001 --end 1120
python3 sequencecheck.py "/path/to/shots" -r --prefix "beauty." --json > report.json
```

For a sequence with only `beauty.1001.exr` and `beauty.1004.exr`, checking frames 1001 through 1004 returns

```text
FAIL ./beauty.#.exr 2 files
   missing [[1002, 1003]]
```

Both endpoints are inclusive. Without explicit bounds, only internal gaps are detectable. For shots of different lengths, check each shot with its own expected range.

## Install the command (optional)

From the unpacked folder, run the following in a Python 3.10+ virtual environment.

```sh
python -m pip install .
sequencecheck ./renders -r --ext exr --ext dpx --json
```

Use the extension filter to check final renders without counting JPG proxies or PNG review files. Repeat `--ext` for multiple formats. Dots and case are optional. If nothing matches, the command exits with code 2. Python packaging tools may download build dependencies during installation. Scanning runs offline.

## What it checks

- Missing frames grouped into inclusive intervals, even across very large gaps
- Numbers outside the requested range, zero-byte files and duplicate frame numbers
- Inconsistent minimum padding, with natural rollovers such as 9999 to 10000 allowed

Each directory, exact prefix and case-insensitive extension forms a separate sequence. The final run of digits before the extension is the frame number. A dash is a separator, not a negative sign. Supported extensions are EXR, DPX, PNG, TIF, TIFF, JPEG, JPG, TGA, BMP and WebP. Symlink entries are skipped. With mixed padding, the shortest observed width is the baseline. Numbered stills may also match.

Exit 0 means all matching sequences passed. Exit 1 indicates findings. Exit 2 indicates no matches, invalid input or a read error. JSON reports include file names, so review them before sharing. The tool cannot detect a wholly absent pass, corrupt pixels, repeated visual content or incomplete nonempty writes. Run after rendering finishes.

## Contributing

See [open work](https://github.com/manishvk514/sequencecheck/issues) for possible contributions. Describe the proposed behavior before making large changes.

Run `python3 -m unittest -v` from the project root. For a bug report include the Python version, operating system, anonymized file names, command and expected result. Keep client footage private. Include a regression test with behavior changes. Disclose AI assistance in contributions.

Initial implementation and tests developed with AI assistance. MIT licensed.
