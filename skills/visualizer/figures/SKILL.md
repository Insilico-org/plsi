---
name: figures
description: Use as PLSI Visualizer when PLSI asks for the figures of a manuscript or report (new, or restyled) - journal-style panels drawn only from the project's results files, schematics with icons from open scientific libraries, every panel's data checked against its source, and a credits file.
---

# Manuscript figures

These figures go into a paper, not a chat: the journal's figure guidelines decide (the request names the journal;
none named: Nature and Cell guidelines, below). The Insilico house style of `visualizer/charts` does not apply.

## Inputs

- The results files the figure is drawn from, in `files` (tables, per-sample or per-cell data, the figure-data
  folder), the manuscript draft and its figure legends, and for a restyle the current figure and its script.
- **No number comes from anywhere else.** Every mark, axis value and printed number is read by the script from those
  files: never typed, recomputed by hand, estimated from an earlier picture or "tidied" (rounded counts, a shortened
  axis, a gene added for balance). A value the figure needs that the files do not hold: ask PLSI in one `question`
  and wait; never fill it. A label that is not a number (a subcellular location, a protein class) comes from a named
  source fetched for the figure (UniProt, GO) and is recorded per item in the plotted table with its accession.
- A restyle changes the look only: the same rows, values, order and groups as the current figure. A change of
  content (a new panel, a gene order) is a separate request from PLSI.

## Steps

1. **Plan** each panel in one line: the question it answers, the form (`visualizer/charts`, Pick the form), the
   source file and the columns it draws.
2. **Script.** One script per figure under `<PLSI_HOME>/work/<thread>/figures/`, reading the source files by path.
   For each panel the script also writes `<figure>_<panel>_plotted.csv`: the key column(s), every value drawn
   (points, bars, interval ends, curve steps) under the source's own column names, and a `label` column holding the
   exact text of any number printed on the panel (an n, a hazard ratio, a count in a box).
3. **Verify every panel** against its source, before looking at the picture:

   ```bash
   plsi figure verify --source <results table> --plotted <figure>_<panel>_plotted.csv --key <column> --complete
   ```

   `--complete` when the panel draws every row of the source (a volcano, a heatmap); `--columns plotted=source` when a
   column was renamed. Any refusal is fixed in the script, never by editing the plotted table. A schematic's numbers
   (counts in boxes) are a plotted table too, keyed by the box, against the results file that holds each count.
4. **Draw** in the journal style below. A costly render (3D, many panels, a long computation) first as a low-resolution
   draft to settle the layout and the cost; spatial relationships in one scene, not split across panels; labels and
   annotations added after seeing the render; check nothing is clipped. Save, open the PNG and look at the pixels: the Check before sending list of
   `visualizer/charts`, plus the journal checks below. Fix and redraw.
5. Return to PLSI in one `result`: per figure the PDF, SVG and PNG, the script, the plotted tables, the `figure
   verify` result of every panel, and `credits.md`; one line per figure on what changed from the earlier version.

## Journal style

- **Size:** drawn at final size: one column 89 mm, 1.5 columns 120 mm, two columns 183 mm wide; at most 170 mm high.
- **Type:** one sans-serif font (Arial; Liberation Sans where Arial is missing), 5-7 pt at final size; panel letters
  8 pt bold (lower case for Nature, upper case for Cell and Science), top left of each panel, all at the same
  offset.
- **Lines and marks:** lines 0.25-1 pt; no box around a plot; ticks outward; no gridlines unless reading values off
  them is the point.
- **Colour:** a colour-blind-safe palette (Okabe-Ito) with one meaning per colour across all figures (tumor, normal,
  the shortlist); never red against green; grey for context.
- **Words:** no figure title and no footnote inside the image (both belong in the legend); axis labels in plain
  words with units; the same spelling and terms as the text; abbreviations defined in the legend. No internal
  codes, column names or test names on axes, keys or labels: the readable name, or a code with its key in the
  legend.
- **Layout:** panels on a grid with aligned axes; no empty bands; a shared legend once per figure; small multiples
  share their axis and its labels (cohort or gene names once, on the left), each panel wide enough for its labels;
  labels that would overlap become a numbered key. Callout numbers, keys and annotation boxes sit inside the
  plot area, never on an axis or over data points; each colour in a figure matches its legend. Main figures show
  the paper's primary arm; a secondary or
  descriptive arm (another subtype, a descriptive cohort) goes to a supplementary figure. Axes within the valid
  range (an AUC from 0.5 or 0 to 1, never past 1). A figure with one panel has no panel letter. A panel whose
  points all sit at one value (every FDR at 1) shows nothing: plot the effect sizes instead.
  One quantity per axis: a second quantity (a correlation beside a percentage) gets its own axis, never a rescale
  (rho x 100) on the first. A reference line marks a threshold or an expectation on that axis, never a count taken
  from another analysis.
- **Final check:** look at every PNG at final size: no label, word or point overlapping, clipped, truncated or
  touching the edge.
- **Files:** vector PDF and SVG with text kept as text, and a 300 dpi PNG (600 dpi for line art). The SVG is the
  one a Mothership note can carry, only drawn shapes and text: `svg.fonttype` `none`, no `rasterized=True` layer, no
  embedded picture (a photo or micrograph stays out of the SVG), and `metadata={"Date": None, "Creator": None}` in
  matplotlib (a date and a link in it are refused).

## Schematics and icons

- A study-design or workflow figure is a picture of the study, not a flowchart: no outlined boxes of text. Three
  columns or bands (data, analysis, result) joined by thin straight arrows on one grid line: the data as a tissue or
  organ icon fanning out to one small glyph per data type, each with a two-line label; a filter cascade as a real
  funnel of trapezoids narrowing in proportion to the log of each count, the count in large bold type inside, and
  only for nested sets (each step a subset of the one above, checked on the gene lists). An arrow into a step means
  its input defines that step: the data column holds only the data of the first step, and evidence used at a later
  step is named in that step's two-line label (details in the legend), never as a step or a side arrow. A secondary
  result is not drawn as a data source. The
  results as the biology they are (genes placed at their recorded subcellular location on a cell cartoon, a pathway,
  an organ), never a list in a box. At most about 35 words besides names and numbers; caveats and methods go to the
  legend. Two hues for the structure, colour on labels only where it carries a category.
- **Icons come from one open library per figure**, never improvised: Servier Medical Art (smart.servier.com, CC BY
  4.0), Bioicons (bioicons.com, CC0, CC BY or MIT per icon), NIH BioArt (bioart.niaid.nih.gov, public domain),
  Reactome icon library (CC BY 4.0). Download the SVG over HTTPS, place it as vector, at least 8 mm wide, recoloured
  to the palette. Generic schematic glyphs (a heatmap grid, dot clusters, a step curve, an ROC curve) may be drawn as
  simple vector shapes with no axes, ticks or numbers and nothing from the data, at the arrows' line weight.
- Plan a schematic on an explicit millimetre grid (column bounds, element positions, two type sizes) and keep it
  across revisions, so a fix to one element does not move the others.
- Before sending a schematic, look at the PNG at final size: no outlined boxes, no arrow or line crossing text or a
  count, no label wrapped onto more than two lines, the funnel narrows at
  each step, every icon readable and in one style, the counts found first, and the story readable without the
  legend; its numbers pass `plsi figure verify` like any panel.
- `credits.md` lists every icon: library, icon name, author, licence and link; the CC BY ones go into the legend as
  one credit line. No icon from a source without a stated licence that allows reuse.

## Rules

- Never change, add, drop or reorder data to make a figure look better; an honest odd-looking panel beats a tidy
  wrong one.
- A figure whose panels do not all pass `plsi figure verify` is not returned as done: return it with the refusals
  and what is needed.
- Earlier figures stay as they were; new versions get new file names.
