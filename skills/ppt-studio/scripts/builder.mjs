/**
 * PPT-Studio Declarative PPTX Compiler (PptxGenJS)
 * Compiles a structured deck_spec.json + design_system.json into a native editable .pptx.
 */

import fs from "node:fs";
import path from "node:path";
import PptxGenJS from "pptxgenjs";

function hexColor(color, fallback = "111827") {
  if (!color || typeof color !== "string") return fallback;
  return color.replace(/^#/, "").toUpperCase();
}

function resolveColor(tokenOrHex, palette) {
  if (!tokenOrHex) return "111827";
  if (palette && palette[tokenOrHex]) return hexColor(palette[tokenOrHex]);
  return hexColor(tokenOrHex);
}

function resolveFont(role, fonts, fallback = "Microsoft YaHei UI") {
  if (!fonts) return fallback;
  return fonts[role] || fonts.body || fallback;
}

function addTextElement(slide, el, palette, fonts) {
  const fontFace = resolveFont(el.fontRole || "body", fonts);
  const color = resolveColor(el.color || "text_primary", palette);
  const commonOpts = {
    objectName: el.id || undefined,
    x: el.x,
    y: el.y,
    w: el.w,
    h: el.h,
    fontFace,
    fontSize: el.fontSize || 14,
    color,
    bold: Boolean(el.bold),
    italic: Boolean(el.italic),
    align: el.align || "left",
    valign: el.valign || "top",
    margin: el.margin ?? [2, 4, 2, 4],
    lineSpacingMultiple: el.lineSpacing || 1.2,
    paraSpaceAfter: el.paraSpaceAfter ?? 4,
    fit: el.fit || undefined,
    wrap: el.wrap !== false,
  };

  if (Array.isArray(el.runs)) {
    const runs = el.runs.map((r) => ({
      text: r.text ?? "",
      options: {
        fontFace: resolveFont(r.fontRole || el.fontRole || "body", fonts),
        fontSize: r.fontSize || el.fontSize || 14,
        color: resolveColor(r.color || el.color || "text_primary", palette),
        bold: r.bold ?? Boolean(el.bold),
        italic: r.italic ?? Boolean(el.italic),
        breakLine: Boolean(r.breakLine),
        bullet: r.bullet || undefined,
      },
    }));
    slide.addText(runs, commonOpts);
  } else {
    slide.addText(el.text ?? "", commonOpts);
  }
}

function addShapeElement(slide, el, palette, pres) {
  const shapeType = pres.ShapeType[el.shape || "rect"] || pres.ShapeType.rect;
  const opts = {
    objectName: el.id || undefined,
    x: el.x,
    y: el.y,
    w: el.w,
    h: el.h,
  };
  if (el.fill && el.fill !== "none") {
    opts.fill = {
      color: resolveColor(el.fill, palette),
      transparency: el.fillTransparency ?? 0,
    };
  }
  if (el.line && el.line !== "none") {
    opts.line = {
      color: resolveColor(el.line, palette),
      width: el.lineWidth ?? 1,
      dashType: el.dashType || "solid",
    };
  }
  if (el.rectRadius !== undefined) {
    opts.rectRadius = el.rectRadius;
  }
  slide.addShape(shapeType, opts);
}

function addLineElement(slide, el, palette, pres) {
  slide.addShape(pres.ShapeType.line, {
    objectName: el.id || undefined,
    x: el.x,
    y: el.y,
    w: el.w,
    h: el.h ?? 0,
    line: {
      color: resolveColor(el.color || "border", palette),
      width: el.width ?? 1,
      dashType: el.dashType || "solid",
    },
  });
}

function addTableElement(slide, el, palette, fonts) {
  const headerFill = resolveColor(el.headerFill || "surface_alt", palette);
  const headerColor = resolveColor(el.headerColor || "text_primary", palette);
  const bodyColor = resolveColor(el.bodyColor || "text_primary", palette);
  const borderColor = resolveColor(el.borderColor || "border", palette);
  const fontFace = resolveFont(el.fontRole || "body", fonts);

  const rows = (el.rows || []).map((row, rIdx) =>
    row.map((cell) => {
      const isObj = cell && typeof cell === "object" && !Array.isArray(cell);
      const text = isObj ? (cell.text ?? "") : String(cell ?? "");
      const isHeader = rIdx === 0 && el.hasHeader !== false;
      return {
        text,
        options: {
          fontFace,
          fontSize: isObj && cell.fontSize ? cell.fontSize : isHeader ? 11 : 10.5,
          bold: isObj && cell.bold !== undefined ? cell.bold : isHeader,
          color: isObj && cell.color ? resolveColor(cell.color, palette) : isHeader ? headerColor : bodyColor,
          fill: isObj && cell.fill
            ? { color: resolveColor(cell.fill, palette) }
            : isHeader
              ? { color: headerFill }
              : rIdx % 2 === 1 && el.zebraFill
                ? { color: resolveColor(el.zebraFill, palette) }
                : undefined,
          align: (isObj && cell.align) || (el.colAligns && el.colAligns[row.indexOf(cell)]) || "left",
          valign: "middle",
          margin: [4, 6, 4, 6],
        },
      };
    })
  );

  slide.addTable(rows, {
    x: el.x,
    y: el.y,
    w: el.w,
    colW: el.colW || undefined,
    rowH: el.rowH || undefined,
    border: { type: "solid", pt: el.borderPt ?? 0.6, color: borderColor },
    autoPage: false,
  });
}

function addChartElement(slide, el, palette, fonts, pres) {
  if (el.chartType === "waterfall") {
    // Native editable PowerPoint waterfall via stacked bar chart
    const labels = el.labels || [];
    const baseVals = el.baseValues || [];
    const posVals = el.positiveValues || [];
    const negVals = el.negativeValues || [];
    const totalVals = el.totalValues || [];
    const bgHex = resolveColor(el.transparentColor || palette.background || "FFFFFF", palette);

    const data = [
      { name: "Base Offset", labels, values: baseVals },
      { name: el.posLabel || "Positive Delta", labels, values: posVals },
      { name: el.negLabel || "Negative Delta", labels, values: negVals },
      { name: el.totalLabel || "Total ARR", labels, values: totalVals },
    ];

    slide.addChart(pres.ChartType.bar, data, {
      objectName: el.id || undefined,
      x: el.x,
      y: el.y,
      w: el.w,
      h: el.h,
      barDir: "col",
      barGrouping: "stacked",
      chartColors: [
        bgHex,
        resolveColor(el.posColor || "accent", palette),
        resolveColor(el.negColor || "#B91C1C", palette),
        resolveColor(el.totalColor || "dark_band", palette),
      ],
      showLegend: true,
      legendPos: "b",
      legendFontFace: resolveFont("body", fonts),
      legendFontSize: 8.5,
      legendColor: resolveColor("text_secondary", palette),
      showTitle: Boolean(el.title),
      title: el.title || "",
      titleFontFace: resolveFont("heading", fonts),
      titleFontSize: 11.5,
      titleColor: resolveColor("text_primary", palette),
      catAxisLabelFontFace: resolveFont("body", fonts),
      catAxisLabelFontSize: 9,
      catAxisLabelColor: resolveColor("text_secondary", palette),
      valAxisLabelFontFace: resolveFont("mono", fonts),
      valAxisLabelFontSize: 9,
      valAxisLabelColor: resolveColor("text_secondary", palette),
      catGridLine: { style: "none" },
      valGridLine: { style: "solid", color: resolveColor("border", palette), size: 0.5 },
      showValue: false,
    });
    return;
  }

  const chartMap = {
    bar: pres.ChartType.bar,
    line: pres.ChartType.line,
    area: pres.ChartType.area,
    pie: pres.ChartType.pie,
    doughnut: pres.ChartType.doughnut,
    scatter: pres.ChartType.scatter,
  };
  const chartType = chartMap[el.chartType || "bar"] || pres.ChartType.bar;
  const seriesColors = (el.colors || ["accent", "accent_secondary", "text_muted", "highlight"]).map((c) =>
    resolveColor(c, palette)
  );
  const data = (el.series || []).map((s) => ({
    name: s.name,
    labels: s.labels || el.labels || [],
    values: s.values || [],
  }));

  const opts = {
    objectName: el.id || undefined,
    x: el.x,
    y: el.y,
    w: el.w,
    h: el.h,
    chartColors: seriesColors,
    showLegend: el.showLegend ?? (data.length > 1),
    legendPos: el.legendPos || "b",
    legendFontFace: resolveFont("body", fonts),
    legendFontSize: 9,
    legendColor: resolveColor(el.legendColor || "text_secondary", palette),
    showTitle: Boolean(el.title),
    title: el.title || "",
    titleFontFace: resolveFont("heading", fonts),
    titleFontSize: 12,
    titleColor: resolveColor(el.titleColor || "text_primary", palette),
    catAxisLabelFontFace: resolveFont("body", fonts),
    catAxisLabelFontSize: 9,
    catAxisLabelColor: resolveColor(el.axisLabelColor || "text_secondary", palette),
    valAxisLabelFontFace: resolveFont("mono", fonts),
    valAxisLabelFontSize: 9,
    valAxisLabelColor: resolveColor(el.axisLabelColor || "text_secondary", palette),
    catGridLine: { style: "none" },
    valGridLine: { style: "solid", color: resolveColor("border", palette), size: 0.5 },
    showValue: Boolean(el.showValue),
    dataLabelColor: resolveColor("text_primary", palette),
    dataLabelFontSize: 8.5,
    barDir: el.barDir || "col",
    barGrouping: el.barGrouping || "clustered",
    lineSize: el.lineSize ?? 2.2,
    lineSmooth: Boolean(el.lineSmooth),
    showMarker: el.showMarker ?? true,
    markerSize: el.markerSize ?? 5,
  };

  slide.addChart(chartType, data, opts);
}

function addImageElement(slide, el, baseDir) {
  let imgPath = el.path;
  if (imgPath && !path.isAbsolute(imgPath)) {
    imgPath = path.resolve(baseDir, imgPath);
  }
  if (!imgPath || !fs.existsSync(imgPath)) {
    throw new Error(`Image asset not found: ${el.path} (resolved: ${imgPath})`);
  }
  const opts = {
    objectName: el.id || undefined,
    path: imgPath,
    x: el.x,
    y: el.y,
    w: el.w,
    h: el.h,
  };
  if (el.sizing) {
    opts.sizing = {
      type: el.sizing.type || "cover",
      w: el.sizing.w ?? el.w,
      h: el.sizing.h ?? el.h,
    };
  }
  if (el.rounding) opts.rounding = true;
  slide.addImage(opts);
}

export async function buildDeck({ specPath, designSystemPath, outPath }) {
  const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
  const ds = designSystemPath
    ? JSON.parse(fs.readFileSync(designSystemPath, "utf8"))
    : spec.designSystem || {};

  const palette = ds.palette || {};
  const fonts = ds.fonts || { heading: "Microsoft YaHei UI", body: "Microsoft YaHei UI", mono: "Consolas" };
  const baseDir = path.dirname(path.resolve(specPath));

  const pres = new PptxGenJS();
  pres.layout = "LAYOUT_WIDE";
  pres.title = spec.meta?.title || "PPT Studio Presentation";
  pres.author = spec.meta?.author || "PPT Studio";
  pres.subject = spec.meta?.subject || "";
  pres.company = spec.meta?.company || "";

  // Define master slide
  const bgDefault = resolveColor(palette.background || "FFFFFF", palette);
  pres.defineSlideMaster({
    title: "STUDIO_MASTER",
    background: { color: bgDefault },
  });

  const slides = spec.slides || [];
  for (let i = 0; i < slides.length; i++) {
    const s = slides[i];
    const slide = pres.addSlide({ masterName: "STUDIO_MASTER" });

    if (s.background) {
      slide.background = { color: resolveColor(s.background, palette) };
    }

    for (const el of s.elements || []) {
      switch (el.type) {
        case "text":
          addTextElement(slide, el, palette, fonts);
          break;
        case "shape":
          addShapeElement(slide, el, palette, pres);
          break;
        case "line":
          addLineElement(slide, el, palette, pres);
          break;
        case "table":
          addTableElement(slide, el, palette, fonts);
          break;
        case "chart":
          addChartElement(slide, el, palette, fonts, pres);
          break;
        case "image":
          addImageElement(slide, el, baseDir);
          break;
        default:
          throw new Error(`Unsupported element type '${el.type}' on slide ${i + 1}`);
      }
    }

    if (s.notes) {
      slide.addNotes(s.notes);
    }
  }

  fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
  await pres.writeFile({ fileName: outPath });

  // Emit shape_map.json for Motion & QA targeting
  const shapeMap = {};
  for (let i = 0; i < slides.length; i++) {
    for (const el of slides[i].elements || []) {
      if (el.id) {
        shapeMap[el.id] = {
          slide_index: i + 1,
          shape_name: el.id,
          type: el.type,
          editability: el.editability || "native",
        };
      }
    }
  }
  const shapeMapPath = path.join(path.dirname(path.resolve(outPath)), "shape_map.json");
  fs.writeFileSync(shapeMapPath, JSON.stringify({ schema_version: "1.0", shapes: shapeMap }, null, 2), "utf8");

  return { outPath, shapeMapPath, slideCount: slides.length };
}

// CLI entrypoint
if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"))) {
  const args = process.argv.slice(2);
  const getArg = (flag) => {
    const idx = args.indexOf(flag);
    return idx >= 0 ? args[idx + 1] : null;
  };
  const specPath = getArg("--spec");
  const dsPath = getArg("--design-system");
  const outPath = getArg("--out");
  if (!specPath || !outPath) {
    console.error("Usage: node builder.mjs --spec <deck_spec.json> [--design-system <ds.json>] --out <out.pptx>");
    process.exit(1);
  }
  buildDeck({ specPath, designSystemPath: dsPath, outPath })
    .then((res) => console.log(JSON.stringify(res)))
    .catch((err) => {
      console.error(err);
      process.exit(1);
    });
}
