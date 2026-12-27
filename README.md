<div align="center">
  <img src="native/tern/images/tern.png" width="92" alt="">
  <h1>Tern</h1>
  <p>A free, open-source PDF reader for Apple silicon Macs.</p>
  <p><strong><a href="https://github.com/builtbymatti/Tern/releases/latest/download/Tern-macOS-arm64.zip">Download Tern for Mac ↓</a></strong> &nbsp; · &nbsp; <a href="https://github.com/builtbymatti/Tern/releases/latest">Release notes &amp; checksum</a></p>
  <p>macOS 15+ &nbsp; · &nbsp; Developer ID signed and Apple notarized</p>
</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="native/tern/images/spread.webp">
  <img src="native/tern/images/reader.webp" width="100%" alt="Tern displaying Form &amp; Field, with page thumbnails on the left and zoom controls below the page">
</picture>

**Get started** by unzipping the download and dragging Tern to Applications. Press **⌘O** to open a PDF or drop one onto the window. Switch between a single page and a two-page spread in Settings.

## Opening a 400-page PDF

In this test, Tern took **47% less time** than Adobe Acrobat to show a titled window with first-page text.

[![Median launch to page text on an M1 Pro. Tern 390 ms, Adobe Acrobat 741 ms.](native/tern/images/open.svg)](https://builtbymatti.github.io/Tern/#comparison)

Median of 30 launches per app on an M1 Pro with warm caches. Tern 0.4.0 and Acrobat 26.003.22210 used different window sizes and zoom settings. [Method and test PDF](https://builtbymatti.github.io/Tern/#comparison) · [Raw timings](https://builtbymatti.github.io/Tern/benchmark/open.csv)

## Find a passage and leave a note

<img src="native/tern/images/search.webp" width="49%" alt="Searching for light, with the first of four matches selected"> <img src="native/tern/images/notes.webp" width="49%" alt="A yellow highlight and a margin note comparing two pages">

Press **⌘F** to search and **Return** to jump to the next match. Press **Esc** to keep the words selected, then highlight them or press **⇧⌘N** to add a note.

Drag thumbnails to reorder pages. Right-click a page to rotate, duplicate, extract or delete it. **⌘Z** undoes an edit. **⌘S** saves a separate copy and leaves the original alone.

Tern is an early release tested on macOS 26. Check exported copies before sharing them. PDF signatures and encryption may be lost on export.

<details>
<summary><strong>Build from source</strong></summary>

Tern is written in Blood and uses Apple’s PDFKit for rendering. Install Xcode and [Blood 0.0.24 for macOS arm64](https://github.com/anomalyco/blood/releases/tag/v0.0.24) with `blood` on your PATH.

```sh
cd native/tern
./build.sh
Tern.app/Contents/MacOS/Tern --verify
open Tern.app
```

</details>

[Report a bug](https://github.com/builtbymatti/Tern/issues/new) · [MIT license](LICENSE) · [Font license](type/OFL.txt)
