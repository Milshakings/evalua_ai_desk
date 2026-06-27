# EvaluaLite - Comprehensive Code Audit & Fix Prompt

## 🎯 Objective
Perform a thorough audit of the EvaluaLite application codebase to identify and fix bugs, design issues, performance problems, security vulnerabilities, and compliance gaps. Ensure the application is production-ready for Windows 10/11 deployment also that has an option to see the app in spanish as its a chilean app.

---

## 📋 Audit Checklist

### 1. **Architecture & Design Review**

**Task**: Analyze the overall application architecture and identify design flaws.

**Check for:**
- [ ] Proper separation of concerns (GUI, business logic, data access)
- [ ] Circular dependencies between modules
- [ ] Tight coupling that prevents testing or reusability
- [ ] Missing abstraction layers
- [ ] Inconsistent design patterns across modules
- [ ] Proper use of dependency injection where needed
- [ ] Clear data flow between components

**Questions to answer:**
- Does the FileManager service properly handle all file types (PDF, DOCX, PPTX)?
- Are panels properly decoupled from each other?
- Can components be tested independently?
- Is there a clear event/messaging system for inter-panel communication?

---

### 2. **Code Quality & Best Practices**

**Task**: Review code for Python best practices and maintainability.

**Check for:**
- [ ] PEP 8 compliance (naming conventions, spacing, line length)
- [ ] Proper use of type hints for function parameters and returns
- [ ] Docstrings for all classes and public methods
- [ ] Consistent error handling patterns
- [ ] Proper use of context managers (`with` statements)
- [ ] Avoiding global state and mutable defaults
- [ ] Dead code or unused imports
- [ ] Magic numbers (use named constants instead)
- [ ] Proper use of Python idioms (list comprehensions, generators, etc.)

**Example issues to find:**
```python
# BAD: No type hints, no docstring, poor naming
def process(f):
    data = open(f).read()
    return data

# GOOD: Clear, documented, type-safe
def extract_text_from_pdf(file_path: str) -> str:
    """Extract text content from a PDF file.
    
    Args:
        file_path: Absolute path to the PDF file
        
    Returns:
        Extracted text content as string
        
    Raises:
        FileNotFoundError: If file doesn't exist
        PDFReadError: If PDF is corrupted or encrypted
    """
    with open(file_path, 'rb') as f:
        # Implementation
        pass
```

---

### 3. **Error Handling & Resilience**

**Task**: Ensure robust error handling throughout the application.

**Check for:**
- [ ] Try-except blocks around all I/O operations
- [ ] Proper exception types (not bare `except:`)
- [ ] User-friendly error messages (not stack traces)
- [ ] Logging of errors with appropriate severity
- [ ] Graceful degradation when services fail
- [ ] Validation of user inputs before processing
- [ ] Handling of edge cases (empty files, corrupted files, etc.)
- [ ] Recovery mechanisms for failed operations
- [ ] Timeout handling for long-running operations

**Critical scenarios to test:**
- What happens if Ollama is not running?
- What if a PDF is password-protected or corrupted?
- What if disk space runs out during file save?
- What if the user uploads a 500MB file?
- What if the SQLite database file is locked?

---

### 4. **GUI/UX Issues**

**Task**: Identify user interface problems and usability issues.

**Check for:**
- [ ] Responsive layout on different screen sizes
- [ ] Proper widget sizing and expansion behavior
- [ ] Clear visual feedback for long operations (progress bars, spinners)
- [ ] Disabled buttons when actions aren't available
- [ ] Keyboard navigation support (tab order)
- [ ] Consistent styling across all windows/dialogs
- [ ] Proper focus management
- [ ] Memory leaks from unclosed windows or retained references
- [ ] Threading issues (GUI updates from worker threads)
- [ ] Tooltips for non-obvious controls

**Specific issues to check:**
- Does the PanedWindow allow proper resizing?
- Are there any blocking operations on the main thread?
- Do modal dialogs properly block parent windows?
- Is the chat panel scrolling working correctly?
- Can users cancel long-running AI operations?

---

### 5. **File Handling & Data Processing**

**Task**: Audit all file I/O and document processing logic.

**Check for:**
- [ ] Proper file path handling (use `pathlib.Path`)
- [ ] Cross-platform path compatibility
- [ ] File encoding detection and handling
- [ ] Cleanup of temporary files
- [ ] Handling of large files (streaming vs loading into memory)
- [ ] Proper MIME type detection
- [ ] File locking and concurrent access handling
- [ ] Backup creation before overwriting files

**Test cases:**
- Upload files with special characters in names (spaces, accents, emojis)
- Upload files from network drives or external media
- Process files with different encodings (UTF-8, Latin-1, etc.)
- Handle simultaneous file operations
- Test with read-only file systems

---

### 6. **AI/Ollama Integration**

**Task**: Review the Ollama integration for correctness and reliability.

**Check for:**
- [ ] Proper connection testing and retry logic
- [ ] Timeout handling for slow responses
- [ ] Streaming response handling (if applicable)
- [ ] Token/context window management
- [ ] Model availability verification before use
- [ ] Proper cleanup of AI sessions
- [ ] Handling of model download failures
- [ ] Memory management during inference
- [ ] Prompt injection prevention
- [ ] Rate limiting or queue management

**Critical scenarios:**
- Ollama service crashes mid-generation
- Network connection drops (if using remote Ollama)
- Model runs out of context window
- User cancels generation mid-stream
- Multiple simultaneous AI requests

---

### 7. **Database Operations**

**Task**: Audit SQLite database usage for data integrity.

**Check for:**
- [ ] Proper connection management (close connections)
- [ ] SQL injection prevention (parameterized queries)
- [ ] Transaction management (ACID compliance)
- [ ] Database locking and concurrent access
- [ ] Schema migration strategy
- [ ] Backup and recovery mechanisms
- [ ] Index usage for performance
- [ ] Foreign key constraint enforcement

**Example issues:**
```python
# BAD: SQL injection risk
cursor.execute(f"SELECT * FROM docs WHERE id = {user_input}")

# GOOD: Parameterized query
cursor.execute("SELECT * FROM docs WHERE id = ?", (user_input,))
```

---

### 8. **Performance & Resource Usage**

**Task**: Identify performance bottlenecks and resource leaks.

**Check for:**
- [ ] Memory leaks (unreleased references, unclosed files)
- [ ] CPU-intensive operations blocking the GUI
- [ ] Inefficient algorithms (O(n²) where O(n) possible)
- [ ] Redundant file reads or database queries
- [ ] Caching opportunities
- [ ] Proper use of threading/multiprocessing
- [ ] Large objects kept in memory unnecessarily
- [ ] Efficient text processing (avoid repeated concatenation)

**Profiling targets:**
- PDF text extraction speed
- AI response time
- Document preview rendering
- Database query performance
- Application startup time

---

### 9. **Security & Privacy**

**Task**: Ensure user data is protected and secure.

**Check for:**
- [ ] No hardcoded credentials or API keys
- [ ] Sensitive data not logged
- [ ] Proper file permissions on created files
- [ ] No execution of user-provided code
- [ ] Input sanitization (file names, text content)
- [ ] Protection against path traversal attacks
- [ ] Secure temporary file handling
- [ ] No exposure of internal paths in error messages

**Specific concerns:**
- Can users access files outside allowed directories?
- Are AI prompts logged in plain text?
- Is student data properly anonymized if required?
- Are generated reports stored securely?

---

### 10. **Decreto 170 Compliance**

**Task**: Verify that generated documents meet regulatory requirements.

**Check for:**
- [ ] All mandatory sections present in templates
- [ ] Correct terminology and legal references
- [ ] Proper document structure and formatting
- [ ] Required signatures and approval fields
- [ ] Audit trail for document modifications
- [ ] Compliance validation before document export
- [ ] Warning when mandatory fields are missing
- [ ] Template versioning for regulation updates

**Validation items:**
- Student identification sections
- Assessment methodology documentation
- Intervention plan components
- Progress monitoring framework
- Professional credentials fields
- Parent/guardian consent sections

---

### 11. **Logging & Debugging**

**Task**: Review logging implementation for completeness.

**Check for:**
- [ ] Consistent log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- [ ] Sufficient logging for troubleshooting
- [ ] No sensitive data in logs
- [ ] Log rotation to prevent disk space issues
- [ ] Timestamp and context in log entries
- [ ] Separate logs for different components
- [ ] Performance impact of logging
- [ ] Log viewer/analyzer tools

**Log requirements:**
- All AI interactions (prompts, responses, tokens used)
- File operations (open, save, delete)
- Errors with full context
- User actions for audit trail
- Performance metrics (operation duration)

---

### 12. **Testing & Quality Assurance**

**Task**: Assess test coverage and identify missing tests.

**Check for:**
- [ ] Unit tests for core business logic
- [ ] Integration tests for file processing
- [ ] GUI tests (if applicable)
- [ ] Mock objects for external dependencies
- [ ] Edge case coverage
- [ ] Error condition tests
- [ ] Performance benchmarks
- [ ] Regression test suite

**Priority test areas:**
- Document processors (PDF, DOCX, PPTX)
- Guideline validation logic
- Database operations
- Ollama integration
- Report generation

---

### 13. **Windows Compatibility**

**Task**: Ensure proper Windows 10/11 compatibility.

**Check for:**
- [ ] Windows-style file paths (backslashes)
- [ ] Proper handling of Windows permissions
- [ ] UAC compatibility (no unnecessary admin rights)
- [ ] Windows Defender compatibility (code signing)
- [ ] File association handling
- [ ] Registry usage (if any)
- [ ] Windows-specific dependencies
- [ ] System tray integration (if planned)

**Test on:**
- Windows 10 (version 1909+)
- Windows 11 (all versions)
- Different display scales (100%, 125%, 150%)
- High DPI displays
- Multiple monitors

---

### 14. **Dependencies & Packaging**

**Task**: Review external dependencies and packaging strategy.

**Check for:**
- [ ] All dependencies listed in requirements.txt
- [ ] Version pinning for stability
- [ ] License compatibility for all libraries
- [ ] Minimal dependency footprint
- [ ] No conflicting dependencies
- [ ] Proper PyInstaller configuration
- [ ] Icon and resource bundling
- [ ] Version numbering strategy
- [ ] Update mechanism (if applicable)

**Verify:**
- Application size after packaging
- Startup time from executable
- All resources properly bundled
- No missing DLL errors

---

### 15. **Documentation & User Experience**

**Task**: Ensure proper documentation exists.

**Check for:**
- [ ] README.md with clear setup instructions
- [ ] Inline code comments for complex logic
- [ ] User manual or help documentation
- [ ] Tutorial or getting started guide
- [ ] Troubleshooting guide
- [ ] FAQ section
- [ ] License file
- [ ] Contribution guidelines (if open-sourcing)

---

## 🔍 Specific Code Areas to Audit

### Priority 1: Critical Path
1. **main.py** - Application entry point
2. **main_window.py** - Core UI coordination
3. **ollama_manager.py** - AI integration
4. **file_service.py** - File handling
5. **report_generator.py** - Document creation

### Priority 2: Core Features
6. **chat_panel.py** - Chat interface
7. **document_viewer.py** - Document preview
8. **settings_panel.py** - Configuration
9. **pdf_processor.py** - PDF extraction
10. **db_manager.py** - Database operations

### Priority 3: Supporting Features
11. **logger.py** - Logging system
12. **validator.py** - Input validation
13. **guidelines_selector.py** - Template management
14. **draft_generator.py** - Content generation
15. **prompt_templates.py** - AI prompts

---

## 🛠️ Audit Process

### Step 1: Automated Analysis
Run these tools first:
```bash
# Code quality
pylint src/
flake8 src/
mypy src/

# Security scan
bandit -r src/

# Dependency check
pip-audit

# Test coverage
pytest --cov=src tests/
```

### Step 2: Manual Code Review
For each module:
1. Read through the code completely
2. Check against audit checklist items
3. Document issues in a structured format
4. Classify severity (Critical, High, Medium, Low)
5. Propose specific fixes

### Step 3: Integration Testing
Test these workflows end-to-end:
1. Install application from scratch
2. Open various document types
3. Generate reports with different guidelines
4. Save and reload documents
5. Test error scenarios
6. Verify Decree 170 compliance
7. Check performance under load

### Step 4: Create Fix Plan
Organize findings:
```markdown
## Issue #1: [Title]
- **Severity**: Critical/High/Medium/Low
- **Component**: module_name.py, line XX
- **Description**: Detailed description
- **Impact**: What could go wrong?
- **Reproduction**: Steps to reproduce
- **Proposed Fix**: Specific code changes
- **Test Plan**: How to verify fix works
```

---

## 📊 Audit Report Format

Please provide findings in this structure:

```markdown
# EvaluaLite Audit Report
Date: [DATE]
Audited Version: [VERSION]

## Executive Summary
- Total issues found: X
- Critical: X | High: X | Medium: X | Low: X
- Overall assessment: [Production Ready / Needs Work / Major Issues]

## Critical Issues (Fix Immediately)
1. [Issue description + fix]
2. ...

## High Priority Issues (Fix Before Release)
1. [Issue description + fix]
2. ...

## Medium Priority Issues (Fix Soon)
1. [Issue description + fix]
2. ...

## Low Priority Issues (Future Improvement)
1. [Issue description + fix]
2. ...

## Code Quality Improvements
- [Refactoring suggestions]
- [Performance optimizations]
- [Best practice implementations]

## Testing Gaps
- [Missing test coverage]
- [Test scenarios to add]

## Documentation Needs
- [Missing documentation]
- [Unclear sections]

## Recommendations
- [Strategic improvements]
- [Architecture changes]
- [Future considerations]
```

---

## 🎯 Success Criteria

The application should:
- ✅ Start successfully on Windows 10/11 without errors
- ✅ Process all document types (PDF, DOCX, PPTX) correctly
- ✅ Connect to Ollama and generate coherent drafts
- ✅ Generate Decreto 170 compliant reports
- ✅ Handle errors gracefully without crashes
- ✅ Use <4GB RAM during normal operation
- ✅ Generate drafts in <2 minutes
- ✅ Save/load documents without data loss
- ✅ Log all AI interactions for audit trail
- ✅ Package into working .exe installer

---

## 📝 Instructions for Auditor

1. **Clone the repository** and set up the development environment
2. **Run automated tools** to catch obvious issues
3. **Review each file** systematically using the checklist
4. **Test the application** with real documents
5. **Document all findings** with severity classification
6. **Propose specific fixes** with code examples where possible
7. **Create pull request** or detailed fix document
8. **Verify fixes** don't introduce new issues

---

## 🚀 Post-Audit Actions

After receiving the audit report:
1. Triage issues by severity
2. Create GitHub issues for tracking
3. Fix critical issues immediately
4. Schedule high-priority fixes before launch
5. Plan medium/low priority fixes for updates
6. Update documentation based on findings
7. Add regression tests for fixed bugs
8. Re-audit after major fixes

---

**Ready to audit? Start with automated tools, then proceed with manual review. Focus on critical path components first.**