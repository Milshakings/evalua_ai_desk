# OCR Feature - Quick Reference Card

## 🚀 Launch OCR Scanner
In main EvaluaLite window → Toolbar → Click **"📸 OCR Scanner"** button

---

## 📸 Scanning Operations

### Load Single Image
```
[📁 Select Image] → Choose JPG/PNG → Image appears in preview
```

### Load Multiple Images  
```
[📂 Scan Multiple] → Choose multiple files → Navigate with ← → buttons
```

### Extract Text
```
[🔄 Extract OCR] → Wait 1-5 seconds → Text appears in editor
```

---

## ✏️ Text Editing in OCR Window

- **View**: Extracted text displays in right panel editor
- **Edit**: Click text area and make corrections
- **Clear**: Select all (Ctrl+A) and delete if needed
- **Copy**: (Ctrl+C) to copy text for other uses

---

## 📋 Document Metadata

Two fields to customize your PDF:

```
📄 Nombre del Documento: "Evaluación Estudiantil"
📝 Descripción: "Informe inicial 2024"
```

Both are optional - defaults work fine if you skip them.

---

## 📄 Save as PDF

```
[📄 Save as PDF] 
  ↓
Choose location on computer
  ↓
PDF generated with:
  ✓ Extracted text (formatted)
  ✓ Document name you provided
  ✓ Description  
  ✓ Source image reference
  ✓ Generation timestamp
  ✓ Professional styling
```

---

## 🔄 Integration with Main Workflow

### From PDF Back to EvaluaLite

1. **Return to main window**
2. Click **[📁 Open]**
3. Select your generated PDF file
4. Content appears in Document Viewer (right panel)
5. Now you can:
   - Select guideline in dropdown
   - Click **[✨ Generate Draft]**
   - AI creates structured report
   - Click **[💾 Save]** to output report

---

## ⚙️ Available AI Guidelines

When generating drafts, choose one:

- 📋 **Decreto 170 - PACI** (Special education legal framework)
- 📊 **Informe Psicopedagógico** (Psychopedagogical evaluation)
- 📈 **Plan de Intervención** (Intervention planning)

---

## 🌍 Language Support

### What It Recognizes
- ✅ Spanish (Primary)
- ✅ English (Fallback)
- 🟡 Mixed language documents (handled gracefully)

### UI Language
- All buttons, labels, and messages in Spanish
- Responsive to Spanish workflows

---

## 📊 Performance Timeline

| Operation | Time |
|-----------|------|
| Open OCR Window | Instant |
| Load single image | < 1 sec |
| Load multiple images | 1-2 sec |
| First OCR extract* | 2-3 sec |
| Subsequent OCR | 1-2 sec |
| PDF generation | < 1 sec |
| Open PDF in main window | 1-2 sec |
| Generate AI draft | 5-15 sec |

*First extract is slower because EasyOCR model loads once on startup.

---

## 🎯 Common Workflows

### Workflow A: Single Page Document
```
1. [📁 Select Image]
2. [🔄 Extract OCR]  
3. [📄 Save as PDF]
4. Open in main window
5. Generate draft with guideline
6. Save report
```
**Time**: ~15-20 seconds total

---

### Workflow B: Multi-Page Document (5 pages)
```
1. [📂 Scan Multiple] → Select all 5 images
2. [🔄 Extract OCR] on each page (click Next between)
3. [📄 Save as PDF] → Exports all extracted text
4. Open combined PDF in main window
5. Generate single comprehensive draft
6. Save report
```
**Time**: ~40-50 seconds plus review time

---

### Workflow C: Batch Processing
```
1. [📂 Scan Multiple] → Load 3 documents (12 pages total)
2. For each document:
   - [🔄 Extract OCR]
   - [📄 Save as PDF] with custom name
3. Process each PDF in main window with appropriate guideline
4. Generate 3 separate reports
5. Save all reports
```
**Time**: 2-3 minutes depending on guideline complexity

---

## 🛠️ Toolbar Buttons Reference

### Left Side (Action Buttons)
```
[📁 Select]     → Load single image
[📂 Multiple]   → Load multiple images  
[🔄 Extract]    → Process with OCR
[📄 PDF]        → Export as PDF
[🔄 Clear]      → Reset all data (with confirmation)
```

### Middle/Right (Navigation)
```
[⬅ Anterior]   → Previous image
[Count]        → Current position (e.g., "3/5")
[Siguiente ➡]  → Next image
```

---

## 📱 Interface Sections

### Left Panel
```
┌─────────────────────────┐
│   IMAGE PREVIEW         │
│   (Scaled to fit)       │
│                         │
│   [⬅ 2/5 ➡]            │
│                         │
│   LOADED IMAGES LIST    │
│   • page1.jpg           │
│   • page2.jpg           │
│   • page3.jpg          │
└─────────────────────────┘
```

### Right Panel  
```
┌──────────────────────────────────┐
│ DOCUMENT INFORMATION             │
│ ────────────────────────────────│
│ Nombre: [_________________]      │
│ Descripción: [________________]  │
│ Idiomas: Español, Inglés         │
│                                  │
│ EXTRACTED TEXT                   │
│ ────────────────────────────────│
│                                  │
│ (Editable text area with scroll) │
│                                  │
│                                  │
└──────────────────────────────────┘
```

---

## ❌ Quick Troubleshooting

### "OCR taking too long"
- First time? Normal (model loads) - wait 2-3 sec
- Subsequent times faster
- Huge image? Try smaller resolution

### "Text looks wrong"
- Check image quality (lighting, contrast)
- Manually correct in text editor
- Save corrected version

### "PDF won't save"
- Check folder permissions
- Try saving to Documents folder
- Avoid special characters in filename

### "Window won't open"
- Verify Python packages: `pip install -r requirements.txt`
- Check reportlab installed: `pip show reportlab`
- Restart application

---

## 💾 File Formats Supported

### Input (Images)
- ✅ JPG / JPEG
- ✅ PNG  
- ✅ BMP
- ✅ GIF (static)
- ✅ TIFF

### Output (PDF)
- ✅ Standard PDF format
- ✅ Searchable text (embedded from OCR)
- ✅ Compatible with all PDF readers
- ✅ Professional formatting preserved

---

## 🎓 Example: Educational Document

**Scenario**: Spanish teacher has 3 scanned pages of student evaluation

**Process**:
```
1. Open OCR Scanner
   → [📂 Scan Multiple] → Select 3 pages

2. Extract text
   → [🔄 Extract OCR] → Check quality

3. Create PDF
   → Name: "Evaluación_Integrales_Matemáticas_T1"
   → Desc: "Evaluación trimestral 2024"
   → [📄 Save as PDF]

4. In main window
   → [📁 Open] → Select generated PDF
   → Guideline: "Informe Psicopedagógico"
   → [✨ Generate Draft]

5. Get professional report
   → Structured per guideline
   → Educational terminology
   → Ready for documentation
   → [💾 Save]
```

**Result**: Professional educational evaluation document in ~3-4 minutes!

---

## 🔗 Integration Points

```
OCR Scanner Window
        ↓ (Output: PDF with extracted text)
Document Viewer (Main Window)
        ↓ (Display: Document content)
Guideline Selection (Dropdown)
        ↓ (Choose: Decree 170, Report, Plan)
Chat Panel with AI
        ↓ (Input: Document + Guideline context)
Draft Generation (Ollama Models)
        ↓ (Output: Professional structured report)
Save as Report
        ↓ (Format: TXT or PDF)
Educational Documentation Complete ✅
```

---

## 📚 Learn More

- Detailed docs: `OCR_FEATURE_DOCUMENTATION.md`
- Implementation details: `OCR_IMPLEMENTATION_SUMMARY.md`
- Code examples: See Python files in `src/` directory

---

## 🎯 Key Takeaways

✅ **One-click scanning** - Select image, extract text instantly
✅ **Spanish optimized** - Language priority in processing  
✅ **Professional PDF** - Formatted with metadata
✅ **AI integration** - Feed OCR results to report generation
✅ **Batch ready** - Process multiple documents
✅ **User friendly** - Intuitive interface in Spanish
✅ **Efficient** - Threading prevents UI freezing
✅ **Educational** - Perfect for school documentation

---

**Ready to scan?** Click that **📸 OCR Scanner** button and get started! 🚀
