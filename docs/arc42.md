# Architecture of Puzzleknecht

[Deutsch](arc42.de.md)

Short version based on the [arc42 template](https://docs.arc42.org/home/). The numbers match the sections of the template. The method step by step and the use of `pk-eval` are described in the [README](../README.md), the measurements in [`energy.md`](energy.md).

## 1 Goals

Puzzleknecht shows where a single jigsaw puzzle piece belongs. You photograph the finished picture once (box or poster) and then the piece. The app shows up to three places with their probability and how to turn the piece.

| Rank | Quality goal | Meaning |
|---|---|---|
| 1 | Accuracy | The correct place is among the three suggestions. Uncertain results are marked as uncertain. |
| 2 | Ease of use | Two photos are enough. Nobody has to calibrate anything or confirm the position of the picture. |
| 3 | Privacy | The photos stay on the iPhone until the user sends a report. |
| 4 | Short waiting time and low energy use | The search takes a few seconds. Additional computing steps run only for uncertain pieces. |

The app is for people who do jigsaw puzzles. The repository is also an example for the Green IT lecture at HFT Stuttgart.

## 2 Constraints

- iPhone with iOS 17 or later, SwiftUI and SwiftData
- OpenCV as the only third-party library, included through [opencv-spm](https://github.com/yeatse/opencv-spm) without the module for neural networks
- Distribution through the App Store, test versions through TestFlight
- User interface in German and English, depending on the system language
- One person develops and maintains the app. There is no server to operate.
- The rights to puzzle pictures belong to publishers and illustrators. Test photos are therefore not in the repository. The sample included in the app is a public-domain painting.

## 3 Context

```mermaid
flowchart LR
    user([User])
    pk[["Puzzleknecht"]]
    camera[Camera and<br/>motion sensor]
    photos[Photo library]
    mail[Mail or<br/>share sheet]
    dev([Developer])
    store[App Store<br/>and TestFlight]

    user -- "takes photos, marks placed pieces" --> pk
    pk -- "suggestions, rotation" --> user
    camera -- "photo, tilt" --> pk
    photos -- "selected photo" --> pk
    pk -- "diagnosis, statistics<br/>(sent by the user)" --> mail
    mail --> dev
    dev -- "versions" --> store
    store -- "installation, updates" --> pk
```

The app itself opens no network connection. The links in the settings (review, other apps) are opened by the system. Reports go through the Mail app or the iOS share sheet.

## 4 Solution strategy

- **Classical image processing for the search.** OpenCV moves the piece across the whole picture and compares it. Distinctive image points (SIFT) are compared as well. A learned method is used only to cut out the piece. It is part of iOS (Vision).
- **Search first, then assign to the grid.** The photo of the picture and the puzzle never match exactly. The search therefore returns a position in the image. The cell follows only after subtracting the offset, which the app calculates from its confident matches.
- **Extra work only when needed.** If the best suggestion is below 50%, enlarged sections are compared as well.
- **Method separate from the user interface.** The `PuzzleknechtCore` package does not use SwiftUI. It runs in the tests and in the command line tool `pk-eval`, which measures every change against real photos.

## 5 Building blocks

```mermaid
flowchart TB
    subgraph app["App (Puzzleknecht/)"]
        views["Views<br/>PuzzleListView, NewPuzzleView,<br/>PuzzleDetailView, ResultView"]
        camera["CameraScreen"]
        engine["MatchingEngine"]
        puzzle["Puzzle<br/>(SwiftData)"]
        report["DiagnosisExport,<br/>UsageLog"]
    end
    subgraph core["PuzzleknechtCore"]
        rect["PosterRectification,<br/>PosterOutline"]
        segment["PieceSegmentation,<br/>PreparedPiece"]
        matcher["Matcher,<br/>PreparedPoster"]
        free["FreeSearchIndex"]
        keys["PosterKeypoints"]
        grid["PuzzleGrid,<br/>GridCalibration"]
    end
    cli["pk-eval"]
    vision["Vision (iOS)"]
    opencv["OpenCV"]

    views --> camera
    views --> engine
    views --> puzzle
    views --> report
    camera --> vision
    engine --> rect
    engine --> segment
    engine --> matcher
    puzzle --> grid
    cli --> rect
    cli --> segment
    cli --> matcher
    matcher --> free
    matcher --> keys
    matcher --> grid
    rect --> vision
    segment --> vision
    free --> opencv
    keys --> opencv
```

| Building block | Task |
|---|---|
| Views | List of puzzles, new puzzle, result, settings |
| `CameraScreen` | Camera with a spirit level. About twice per second it checks whether the piece is large enough and completely in the image. |
| `MatchingEngine` | Runs rectification and search off the main thread and keeps the prepared picture of the last used puzzle in memory |
| `Puzzle` | Picture, grid, placed pieces and observed positions of a puzzle |
| `DiagnosisExport`, `UsageLog` | Diagnosis report as a ZIP file, count of the suggestions that fitted, kept on the device |
| `PosterRectification`, `PosterOutline` | Find the picture and its frame line in the photo and rectify it |
| `PieceSegmentation`, `PreparedPiece` | Cut out the piece, straighten it and detect straight outer edges |
| `PreparedPoster`, `Matcher` | Prepare the picture, run the search steps and turn their results into up to three suggestions |
| `FreeSearchIndex` | Searches for the piece in the whole picture, for edge pieces also in the matching border strip |
| `PosterKeypoints` | Compares distinctive image points, in the whole picture and in enlarged sections |
| `PuzzleGrid`, `GridCalibration` | Suggest grids for a piece count, calculate the offset and assign a position to a cell |
| `pk-eval` | Measures hit rate and time per step for a folder of test photos |

## 6 Runtime

### New puzzle

1. The picture is photographed or selected from the photo library.
2. `PosterRectification` looks for the outline against the table and for the frame line inside it. If nothing is found, Vision's rectangle detection follows. Without a result, the photo stays unchanged.
3. If the section is wrong, the corners can be set by hand.
4. `PuzzleGrid` suggests suitable grids based on piece count and aspect ratio. They can be changed.

### Search for a piece

```mermaid
sequenceDiagram
    actor U as User
    participant V as PuzzleDetailView
    participant E as MatchingEngine
    participant S as PieceSegmentation
    participant M as Matcher
    participant P as Puzzle

    U->>V: photograph the piece
    V->>E: locate(photo, picture, placed pieces, offset)
    opt picture not prepared yet
        E->>E: create PreparedPoster
    end
    E->>S: cut out the piece
    S-->>E: image and mask
    E->>M: locate(piece, picture)
    M->>M: free search in the whole picture
    opt piece with a straight edge
        M->>M: search in the border strip
    end
    M->>M: compare distinctive image points
    opt best suggestion below 50%
        M->>M: compare 30 enlarged sections
    end
    M-->>E: up to three suggestions
    E-->>V: result
    V->>P: store a confident position for the offset
    V-->>U: rough area, exact place after a tap
    U->>P: “Fits”: cell counts as placed
```

During the search, the current step is shown on the screen in plain words. If no piece is detected, a hint on taking the photo appears.

### Diagnosis

1. In the result, the user taps “Send diagnosis to the developer” and enters the correct place if it is known.
2. `DiagnosisExport` packs the picture, the photo of the piece and the suggestions into a ZIP file. The correct place is part of the file name.
3. The user sends the file. Once unpacked, it is a test case for `pk-eval` without any changes.

## 7 Deployment

The app runs entirely on the iPhone. Its data is stored in the app's container:

| Place | Content |
|---|---|
| SwiftData database | Puzzles with grid, placed pieces and observed positions. The picture is stored externally as a JPEG. |
| `usage-log.json` in Application Support | Outcome of the last 5,000 searches, without photos and names |
| Settings (`UserDefaults`) | Type of hints, introduction already shown |
| Temporary folder | Diagnosis and statistics to be sent |

`tools/appstore/release.sh` archives the app on the Mac and uploads it to App Store Connect. `tools/appstore/appstore.py` maintains the App Store entry ([steps](appstore/release.md)). TestFlight and the App Store receive the same build. The app detects a test version by its receipt. Only then can the statistics be sent.

## 8 Crosscutting concepts

- **Offset:** In the puzzle, every piece lies in the center of a cell. The distance between the position found and the cell center is therefore the offset between the photo of the picture and the puzzle. `GridCalibration` averages it over matches of 50% or more, pieces confirmed by the user count twice. It counts as known after two observations. Before that, the app can offer the neighboring cell as a further suggestion.
- **Handling uncertainty:** Below 50%, a result is marked as uncertain. If several cells are plausible, the area is colored. With more than 30 plausible cells, a text explains instead that the piece has hardly any detail.
- **Cross-check:** A match of distinctive image points counts only if it agrees with the free search. Repeating patterns such as dark foliage otherwise lead to wrong matches.
- **Memory use:** Image points are computed in tiles of 1,200 pixels. Only one picture is prepared at a time, the old one is released before the new one.
- **Concurrency:** `MatchingEngine` is a Swift actor. Searches run one after the other and off the main thread.
- **Two languages:** The texts are in `Localizable.xcstrings`, the language depends on the system.
- **Tests:** 27 unit tests check the package with artificial images. The hit rate is measured with `pk-eval` on real photos that exist only on the developer's Mac.

## 9 Decisions

| Decision | Reason | Consequence |
|---|---|---|
| Everything on the device | No photos are transferred. No data center runs for the app. | Computing time and memory of the iPhone limit the method. |
| OpenCV instead of a separate neural network | In the feasibility study, DINOv2 found 2 of 24 pieces. DISK with LightGlue gave no additional hit in first place. | No model in the app. For water and sky, no learned method helped either. |
| Free search instead of a window around each cell center | In the test, poster and puzzle were offset by up to 0.47 cells. With the window, 3 of 14 pieces were correct, with free search and offset 10 of 14. | The offset has to be determined. |
| Offset from the app's own matches | Users should not have to count or confirm anything. | For the first pieces, the neighboring cell is still possible. |
| Comparison of sections instead of a more thorough search | The thorough search took 26 s per piece and changed no result in the test set. | About 1 s extra for uncertain pieces. The thorough search remains only in `pk-eval`. |
| Suggest grids and let the user choose | The piece count does not determine the grid. | One more step when creating a puzzle |
| Hints in two stages | The app should not show the whole solution at once. | One extra tap, can be switched off in the settings |
| Suggest placed cells only for a clear match | Placed pieces are excluded. A cell marked by mistake should still be noticed. | From 8 matching image points on, the cell appears with a note. |
| Diagnosis and statistics are sent only by hand | Privacy | There is feedback only if someone sends it. |

## 10 Quality requirements

Measured with `pk-eval` on a Mac (Apple M3) with 19 photos of one puzzle with 1,000 pieces.

| Goal | Scenario | Measured value |
|---|---|---|
| Accuracy | A piece is searched for with a good photo of the picture. | First suggestion correct for 16 of 19, one of the three suggestions for 18 of 19 |
| Short waiting time | A piece is searched for, the picture is already prepared. | 4.0 s on average, previously 12.0 s |
| Short waiting time | A puzzle is opened and the picture is prepared. | About 1.2 s |
| Low memory use | A picture 3,600 pixels wide is prepared. | About 200 MB, without tiles about 2 GB |
| Privacy | A piece is searched for in airplane mode. | No difference, the app needs no network (derived from the code) |

Time and energy use on the iPhone have not been measured yet.

## 11 Risks and technical debt

| Risk or debt | How it is handled |
|---|---|
| The test set consists of 19 photos of a single puzzle. The hit rate can differ for other pictures. | Diagnosis reports provide new test cases. A second picture is planned. |
| Uniform pieces (water, sky) can hardly be found by their image. | The app shows the uncertainty. Comparing the shape with placed neighbors is an open idea. |
| A tilted or badly lit photo of the picture makes all results worse. | Photo tips, corners set by hand, picture can be photographed again later |
| The displayed probabilities are not calibrated. | The statistics of the test versions compare them with the confirmed matches. |
| Preparing a picture still computes two image levels of the earlier window search. They are used only in `Matcher.diagnose`, which is not called anywhere. | Open. Removing them saves computing time and memory. |
| The prepared picture is not stored and is computed again after every start. | Open, noted in `energy.md` |
| OpenCV comes as a precompiled package from a third-party project. | The version is pinned. OpenCV is used only in `FreeSearch.swift` and `Keypoints.swift`. |
| The user interface has no automated tests. | The package has tests, the user interface is checked by hand with the sample puzzle. |
| One person maintains the app. | This description and open source code |

## 12 Glossary

| Term | Meaning |
|---|---|
| Picture | The finished image of the puzzle, photographed from the box or poster |
| Rectify | Convert a picture photographed at an angle into a straight rectangle |
| Grid | Number of columns and rows of a puzzle |
| Cell | Place of a piece in the grid, given as row and column |
| Body | The piece without its knobs, used to determine the scale |
| Position | Where a piece was found in the picture, before it is assigned to a cell |
| Offset | Shift between the photo of the picture and the puzzle, measured in cells |
| Free search | Comparison of the piece with every place in the picture, regardless of the grid |
| SIFT | Method that finds distinctive image points and recognizes them despite rotation |
| Plausible area | Cells that are also possible for an uncertain piece |
