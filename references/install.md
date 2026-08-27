# Install pycaps (one-time per machine)

PyPI publishes a different project also named `pycaps` (Linux capabilities). You need
Franco Zanardi's subtitle library from GitHub.

## 1. Install from GitHub

```bash
python -m pip uninstall -y pycaps UNKNOWN
python -m pip install -r requirements.txt
python -m playwright install chromium
```

`requirements.txt` pins `git+https://github.com/francozanardi/pycaps.git`.

## 2. If `from pycaps import CapsPipelineBuilder` still fails

Installing via pip can produce a broken "UNKNOWN" wheel on some machines. Copy the
source into site-packages instead:

```bash
python -m pip uninstall -y pycaps UNKNOWN
cd /tmp && rm -rf pycaps && git clone --depth 1 https://github.com/francozanardi/pycaps.git
python -c "import sysconfig; print(sysconfig.get_paths()['purelib'])"
# then:
# cp -r /tmp/pycaps/src/pycaps <that-purelib-path>/
python -m pip install platformdirs movielite playwright
python -m playwright install chromium
```

## 3. Verify

```bash
python -c "from pycaps import CapsPipelineBuilder; print('OK')"
ffmpeg -encoders | grep x264
```

You need at least one `libx264` encoder line. pycaps also needs a headless Chromium.
