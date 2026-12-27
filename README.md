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

## Tern and Adobe Acrobat

Tern 0.5.0’s app bundle is **0.23% the size of Acrobat’s**. With the same 400-page PDF open, Tern 0.4.0 used **79% less memory** in our test.

[![Tern and Adobe Acrobat on an M1 Pro. App size of Tern 0.5.0 4.14 MB versus 1.78 GB. Memory of Tern 0.4.0 200 versus 968 MiB, time to first-page text 390 versus 741 ms.](native/tern/images/comparison.svg)](https://builtbymatti.github.io/Tern/#comparison)

We tested Adobe Acrobat 26.003.22210 on an M1 Pro. Memory and opening times are from Tern 0.4.0 and haven’t been repeated with 0.5.0 yet. Each pair of bars has its own scale. Memory is the median physical footprint of each app and its child processes across six launches. Opening times are medians of 30 launches per app with warm caches. The apps used different window sizes and zoom settings.

[Charts, method and test PDF](https://builtbymatti.github.io/Tern/#comparison) · [Memory readings](https://builtbymatti.github.io/Tern/benchmark/memory.csv) · [Opening times](https://builtbymatti.github.io/Tern/benchmark/open.csv)

## Its own PDF engine

Tern 0.5.0 reads, draws and writes PDFs itself, without Apple’s PDFKit. With our 400-page text file, it turns pages and zooms about twice as fast as 0.4.0, counts search results 3.5 times as fast and uses 36% less memory. Scans and very dense drawings are slower in places.

[What got faster, what got slower and how we measured](https://builtbymatti.github.io/Tern/#engine)

## Find a passage and leave a note

<img src="native/tern/images/search.webp" width="49%" alt="Searching for light, with the first of four matches selected"> <img src="native/tern/images/notes.webp" width="49%" alt="A yellow highlight and a margin note comparing two pages">

Press **⌘F** to search and **Return** to jump to the next match. Press **Esc** to keep the words selected, then highlight them or press **⇧⌘N** to add a note.

Drag thumbnails to reorder pages. Right-click a page to rotate, duplicate, extract or delete it. **⌘Z** undoes an edit. **⌘S** saves a separate copy and leaves the original alone.

Tern is an early release tested on macOS 26. You can’t fill in forms yet, and some unusual PDFs may look wrong. Check exported copies before sharing them. Locked files keep their password, but digital signatures are no longer valid in a copy.

<details>
<summary><strong>Build from source</strong></summary>

Tern is written in Blood, including its PDF engine from version 0.5.0 on. Install Xcode and [Blood 0.0.24 for macOS arm64](https://github.com/anomalyco/blood/releases/tag/v0.0.24) with `blood` on your PATH.

```sh
cd native/tern
./build.sh
Tern.app/Contents/MacOS/Tern --verify
open Tern.app
```

</details>

[Report a bug](https://github.com/builtbymatti/Tern/issues/new) · [MIT license](LICENSE) · [Font license](type/OFL.txt)
