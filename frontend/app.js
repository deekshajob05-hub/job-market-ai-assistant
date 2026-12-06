const form = document.getElementById("chat-form");
const questionInput = document.getElementById("question");

const loading = document.getElementById("loading");
const errorBox = document.getElementById("error");

const result = document.getElementById("result");
const answer = document.getElementById("answer");
const sources = document.getElementById("sources");
const chart = document.getElementById("chart");
const table = document.getElementById("table");

const sqlDetails = document.getElementById("sql-details");
const sqlBox = document.getElementById("sql");
const modeBadge = document.getElementById("mode");

const resultLabel = document.getElementById("result-label");
const resultTitle = document.getElementById("result-title");

const suggestionButtons = document.querySelectorAll(".chip, .suggestion");

let lastQuestion = "";


/* =========================================================
   FORM
========================================================= */

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const question = questionInput.value.trim();

    if (!question) {
        showError("Please enter a question.");
        return;
    }

    lastQuestion = question;

    setLoading(true);
    clearError();
    clearResult();

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: question
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail ||
                data.message ||
                "Something went wrong."
            );
        }

        renderResult(data);

    } catch (error) {
        console.error(error);

        showError(
            error.message ||
            "Unable to connect to the server."
        );

    } finally {
        setLoading(false);
    }
});


/* =========================================================
   SUGGESTIONS
========================================================= */

suggestionButtons.forEach((button) => {
    button.addEventListener("click", () => {
        questionInput.value = button.textContent
            .replace(/^[^A-Za-z0-9]+/, "")
            .replace(/\s+/g, " ")
            .trim();

        if (typeof form.requestSubmit === "function") {
            form.requestSubmit();
        } else {
            form.dispatchEvent(
                new Event("submit", { cancelable: true })
            );
        }
    });
});


/* =========================================================
   UI HELPERS
========================================================= */

function setLoading(isLoading) {
    if (loading) {
        loading.classList.toggle(
            "hidden",
            !isLoading
        );
    }

    const button = form?.querySelector(
        "button[type='submit']"
    );

    if (button) {
        button.disabled = isLoading;
    }
}


function clearError() {
    if (!errorBox) return;

    errorBox.textContent = "";
    errorBox.classList.add("hidden");
}


function showError(message) {
    if (!errorBox) return;

    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}


function clearResult() {
    if (!result) return;

    result.classList.add("hidden");

    if (answer) {
        answer.innerHTML = "";
    }

    if (sources) {
        sources.innerHTML = "";
    }

    if (chart) {
        chart.innerHTML = "";
    }

    if (table) {
        table.innerHTML = "";
    }

    if (sqlBox) {
        sqlBox.textContent = "";
    }

    if (sqlDetails) {
        sqlDetails.classList.add("hidden");
    }

    if (modeBadge) {
        modeBadge.textContent = "";
    }

    resetResultHeader();
}


/* =========================================================
   RESULT HEADER
========================================================= */

function resetResultHeader() {
    if (resultLabel) {
        resultLabel.textContent = "AI INSIGHT";
    }

    if (resultTitle) {
        resultTitle.textContent = "Market Analysis";
    }
}


function cleanHeaderText(value) {
    return String(value || "")
        .replace(/^[#\s*_`]+/, "")
        .replace(/[*_`\s]+$/, "")
        .trim();
}


function setResultHeader(label, title) {
    if (resultLabel) {
        resultLabel.textContent = cleanHeaderText(label);
    }

    if (resultTitle) {
        resultTitle.textContent = cleanHeaderText(title);
    }
}


/* =========================================================
   MAIN RESULT
========================================================= */

function renderResult(data) {
    if (!result) return;

    result.classList.remove("hidden");

    // Backend may send the text as "summary" instead of "answer".
    if (!data.answer && data.summary) {
        data.answer = data.summary;
    }

    const mode = data.mode || "";
    const intent = data.intent || "";

    if (modeBadge) {
        // The badge would repeat the header for roadmap answers.
        const badgeText = intent === "career_roadmap"
            ? ""
            : formatIntent(intent || mode);

        modeBadge.textContent = badgeText;
        modeBadge.classList.toggle("hidden", !badgeText);
    }

    if (mode === "blocked") {
        setResultHeader(
            "SAFETY",
            "Request Blocked"
        );

        renderSpecialMessage(
            "Request blocked",
            data.answer ||
            "I can't help with destructive or unsafe database operations."
        );

        return;
    }

    if (mode === "out_of_scope") {
        setResultHeader(
            "JOB MARKET ASSISTANT",
            "Outside Job-Market Scope"
        );

        renderSpecialMessage(
            "Outside job-market scope",
            data.answer ||
            "I can help with Indian tech job-market questions."
        );

        return;
    }

    if (mode === "error") {
        setResultHeader(
            "ERROR",
            "Something Went Wrong"
        );

        renderSpecialMessage(
            "Something went wrong",
            data.answer ||
            "Unable to process your question."
        );

        return;
    }

    if (mode === "rag") {
        setResultHeader(
            "AI INSIGHT",
            getResultTitle(intent)
        );

        renderNormalAnswer(data);
        renderSources(data.sources || []);
        return;
    }

    if (mode === "sql") {
        setResultHeader(
            "MARKET ANALYSIS",
            getResultTitle(intent)
        );

        renderSqlResult(data);
        return;
    }

    setResultHeader(
        "AI INSIGHT",
        getResultTitle(intent)
    );

    renderNormalAnswer(data);
    renderSources(data.sources || []);
}


/* =========================================================
   RESULT TITLE
========================================================= */

function getResultTitle(intent) {
    const titles = {
        career_roadmap: "Career Roadmap",
        job_role_ranking: "Top Job Roles",
        fresher_roles: "Best Jobs for Freshers",
        city_ranking: "Top Hiring Cities",
        company_ranking: "Top Hiring Companies",
        skill_ranking: "Most Demanded Skills",
        salary_insight: "Salary Insights",
        job_count: "Job Market Overview",
        comparison: "Role Comparison",
        general_rag: "Market Insight",
        blocked: "Request Blocked",
        out_of_scope: "Outside Job-Market Scope"
    };

    return titles[intent] || "Market Analysis";
}


/* =========================================================
   SPECIAL MESSAGE
========================================================= */

function renderSpecialMessage(title, message) {
    if (!answer) return;

    answer.innerHTML = `
        <div class="answer-content">
            <h3>${escapeHtml(title)}</h3>
            <p>${escapeHtml(message)}</p>
        </div>
    `;
}


/* =========================================================
   NORMAL ANSWER
========================================================= */

function renderNormalAnswer(data) {
    if (!answer) return;

    const rawAnswer = data.answer || "";

    if (data.intent === "career_roadmap") {
        renderCareerRoadmap(rawAnswer, data);
        return;
    }

    if (data.intent === "comparison") {
        renderComparison(rawAnswer);
        return;
    }

    answer.innerHTML = `
        <div class="answer-content">
            ${renderCleanMarkdown(rawAnswer)}
        </div>
    `;
}


/* =========================================================
   CAREER ROADMAP
========================================================= */

const KNOWN_ROLES = [
    ["data analyst", "Data Analyst"],
    ["data scientist", "Data Scientist"],
    ["business analyst", "Business Analyst"],
    ["data engineer", "Data Engineer"],
    ["machine learning engineer", "Machine Learning Engineer"],
    ["ml engineer", "ML Engineer"],
    ["ai engineer", "AI Engineer"],
    ["software engineer", "Software Engineer"],
    ["software developer", "Software Developer"],
    ["full stack developer", "Full Stack Developer"],
    ["fullstack developer", "Full Stack Developer"],
    ["frontend developer", "Frontend Developer"],
    ["backend developer", "Backend Developer"],
    ["python developer", "Python Developer"],
    ["java developer", "Java Developer"],
    ["devops engineer", "DevOps Engineer"],
    ["cloud engineer", "Cloud Engineer"],
    ["qa engineer", "QA Engineer"],
    ["product manager", "Product Manager"],
    ["mis executive", "MIS Executive"],
    ["operations analyst", "Operations Analyst"]
];


function renderCareerRoadmap(rawText, data) {
    if (!answer) return;

    const role = detectRoadmapRole(rawText, data);

    const cleaned = removeRoadmapNoise(rawText);

    const title = role
        ? role + " Career Roadmap"
        : "Career Roadmap";

    answer.innerHTML = `
        <div class="career-roadmap">

            <div class="roadmap-header">
                <h2>
                    ${escapeHtml(title)}
                </h2>
            </div>

            <div class="roadmap-body">
                ${renderRoadmapContent(cleaned)}
            </div>

        </div>
    `;
}


/* =========================================================
   DETECT ROLE
   Order: user question, retrieved sources, answer text.
   Never returns the word "Career" as a role.
========================================================= */

function findKnownRole(text) {

    const lower = String(text || "")
        .toLowerCase()
        .replace(/[-_]/g, " ")
        .replace(/\s+/g, " ");

    let best = "";
    let bestCount = 0;

    for (const [key, label] of KNOWN_ROLES) {

        const matches = lower.match(
            new RegExp("\\b" + key + "\\b", "g")
        );

        const count = matches ? matches.length : 0;

        if (count > bestCount) {
            best = label;
            bestCount = count;
        }
    }

    return best;
}


function detectRoadmapRole(rawText, data) {

    // 1. The user's question
    const fromQuestion = findKnownRole(lastQuestion);

    if (fromQuestion) {
        return fromQuestion;
    }

    // 2. Source titles such as "Role: Data Analyst - Fresher"
    const sourceList = Array.isArray(data && data.sources)
        ? data.sources
        : [];

    const roleCounts = {};

    sourceList.forEach(item => {

        const title = typeof item === "string"
            ? item
            : String((item && item.title) || "");

        if (!/^role:/i.test(title.trim())) {
            return;
        }

        const roleName = title
            .trim()
            .replace(/^role:\s*/i, "")
            .split(/\s+-\s+/)[0]
            .trim();

        if (roleName) {
            roleCounts[roleName] = (roleCounts[roleName] || 0) + 1;
        }
    });

    const topRole = Object.keys(roleCounts).sort(
        (a, b) => roleCounts[b] - roleCounts[a]
    )[0];

    if (topRole) {
        return findKnownRole(topRole) || topRole;
    }

    // 3. The answer text itself
    return findKnownRole(rawText);
}


/* =========================================================
   STRIP SOURCES FROM ANSWER TEXT
   Sources must only render in the separate sources section.
========================================================= */

function isSourcesHeadingLine(line) {

    const plain = String(line || "")
        .replace(/[#*_`]/g, "")
        .trim();

    return /^sources?\s*:?$/i.test(plain);
}


function stripSourcesFromAnswer(text) {

    const lines = String(text || "")
        .replace(/\r/g, "")
        .split("\n");

    const cutAt = lines.findIndex(isSourcesHeadingLine);

    let kept = cutAt === -1
        ? lines
        : lines.slice(0, cutAt);

    // Source lines left behind without a heading,
    // for example "Role: Data Analyst · 0.687"
    const sourceLine =
        /^(?:[-*•]\s*)?[A-Za-z][\w ]*:\s.+·\s*\d\.\d{2,3}\s*$/;

    while (kept.length > 0) {

        const last = kept[kept.length - 1].trim();

        if (last === "" || sourceLine.test(last)) {
            kept = kept.slice(0, -1);
            continue;
        }

        break;
    }

    return kept.join("\n").trim();
}


/* =========================================================
   REMOVE ROADMAP NOISE
========================================================= */

function removeRoadmapNoise(text) {

    const cleanedText = stripSourcesFromAnswer(
        cleanMarkdownText(text)
    );

    const resultLines = [];

    for (const line of cleanedText.split("\n")) {

        const trimmed = line.trim();

        if (!trimmed) {
            resultLines.push("");
            continue;
        }

        const plain = trimmed
            .replace(/^#{1,6}\s*/, "")
            .replace(/[*_`]/g, "")
            .trim();

        // Any title line ending in "Career Roadmap", for example
        // "### Career Roadmap", "**Career Roadmap**",
        // "Career Career Roadmap", "Data Analyst Career Roadmap"
        if (
            /^(?:[\w\s\/&+.-]{0,40}?\s)?career\s+roadmap\s*:?$/i.test(plain)
        ) {
            continue;
        }

        if (/^(ai\s+insight|market\s+analysis)$/i.test(plain)) {
            continue;
        }

        if (
            /^based on the provided job market (data|knowledge)/i.test(
                plain
            )
        ) {
            continue;
        }

        resultLines.push(line);
    }

    return resultLines
        .join("\n")
        .trim();
}


/* =========================================================
   ROADMAP CONTENT
========================================================= */

function cleanHeadingText(value) {

    return String(value || "")
        .replace(/\*\*/g, "")
        .replace(/[_`]/g, "")
        .replace(/\s*:\s*$/, "")
        .trim();
}


function isSectionLabel(text) {

    const plain = String(text || "")
        .replace(/\*\*/g, "")
        .trim();

    // "Understand the Entry Points:" with nothing after the colon
    if (
        /:$/.test(plain) &&
        plain.length <= 60 &&
        !plain.slice(0, -1).includes(":") &&
        plain.split(/\s+/).length >= 2
    ) {
        return true;
    }

    // "**Understand the Entry Points**" fully bold, no colon
    return /^\*\*[^*]+\*\*$/.test(String(text || "").trim()) &&
        plain.length <= 60;
}


function renderRoadmapContent(text) {

    const lines = String(text || "").split("\n");

    const output = [];

    let bullets = [];


    function flushBullets() {

        if (bullets.length === 0) {
            return;
        }

        output.push("<ul>");

        bullets.forEach(item => {
            output.push(
                `<li>${renderInlineMarkdown(item)}</li>`
            );
        });

        output.push("</ul>");

        bullets = [];
    }


    let prevShortItem = false;

    for (let i = 0; i < lines.length; i++) {

        const rawLine = lines[i];

        const wasShortItem = prevShortItem;

        prevShortItem = false;

        const indent = rawLine.match(/^\s*/)[0].length;

        const line = rawLine
            .trim()
            .replace(/\\\*/g, "*")
            .replace(/\\_/g, "_");

        if (!line) {
            flushBullets();
            continue;
        }


        /*
         * Numbered section: "1. Understand the Entry Points"
         * becomes a proper section heading.
         */
        const numbered = line.match(
            /^(?:#{1,6}\s*)?\d+[.)]\s+(.+)$/
        );

        if (numbered) {

            flushBullets();

            let headingText = numbered[1];
            let remainder = "";

            const cleanLength = cleanHeadingText(headingText).length;

            if (cleanLength > 90 && headingText.includes(":")) {

                const colonIndex = headingText.indexOf(":");

                remainder = headingText.slice(colonIndex + 1).trim();
                headingText = headingText.slice(0, colonIndex);
            }

            output.push(
                `<h3>${escapeHtml(cleanHeadingText(headingText))}</h3>`
            );

            if (remainder) {
                output.push(
                    `<p>${renderInlineMarkdown(remainder)}</p>`
                );
            }

            continue;
        }


        /*
         * Markdown heading.
         */
        if (/^#{1,6}\s+/.test(line)) {

            flushBullets();

            const heading = cleanHeadingText(
                line.replace(/^#{1,6}\s+/, "")
            );

            if (
                !heading ||
                /^(market analysis|career roadmap|sources)$/i.test(
                    heading
                )
            ) {
                continue;
            }

            output.push(
                `<h3>${escapeHtml(heading)}</h3>`
            );

            continue;
        }


        /*
         * Bullet line. A top-level bullet that is only a label,
         * for example "* Understand the Entry Points:", is a
         * section heading. Nested bullets and bullets with text
         * after the label stay as bullets.
         */
        if (/^[-*•]\s+/.test(line)) {

            const itemText = line
                .replace(/^[-*•]\s+/, "")
                .trim();

            if (indent < 2 && isSectionLabel(itemText)) {

                flushBullets();

                output.push(
                    `<h3>${escapeHtml(cleanHeadingText(itemText))}</h3>`
                );

                continue;
            }

            bullets.push(itemText);

            continue;
        }


        /*
         * Standalone label line, with or without bold:
         * "Build the Most Requested Skills:"
         */
        if (isSectionLabel(line)) {

            flushBullets();

            output.push(
                `<h3>${escapeHtml(cleanHeadingText(line))}</h3>`
            );

            continue;
        }


        /*
         * Bold label followed by text.
         */
        const boldMatch = line.match(
            /^\*\*(.+?)\*\*:?\s+(.+)$/
        );

        if (boldMatch) {

            flushBullets();

            output.push(
                `<p><strong>${escapeHtml(boldMatch[1].trim())}:</strong> ${renderInlineMarkdown(boldMatch[2].trim())}</p>`
            );

            continue;
        }


        /*
         * Two or more short plain lines in a row, such as
         * "Analytical skills" / "Computer Science", are list items.
         */
        if (isShortItemLine(line)) {

            const nextLine = (lines[i + 1] || "").trim();

            if (wasShortItem || isShortItemLine(nextLine)) {

                bullets.push(line);

                prevShortItem = true;

                continue;
            }
        }


        /*
         * Split inline bullets.
         */
        const inlineBullets =
            splitInlineBullets(line);

        if (inlineBullets.length > 1) {

            inlineBullets.forEach(item => {
                bullets.push(item);
            });

            continue;
        }


        flushBullets();

        output.push(
            `<p>${renderInlineMarkdown(line)}</p>`
        );
    }


    flushBullets();

    return output.join("");
}


function isShortItemLine(text) {

    const value = String(text || "").trim();

    return (
        value.length >= 2 &&
        value.length <= 50 &&
        !/[.:!?]$/.test(value) &&
        !/^[#*\-\u2022\d]/.test(value)
    );
}


/* =========================================================
   INLINE BULLET SPLITTER
========================================================= */

function splitInlineBullets(text) {

    const cleaned = text
        .replace(/\\\*/g, "*")
        .trim();

    const parts = cleaned
        .split(/\s+\*\s+/)
        .map(item => item.trim())
        .filter(Boolean);

    if (parts.length > 1) {

        return parts
            .map(item =>
                item
                    .replace(/^\*\s*/, "")
                    .trim()
            );
    }

    return [];
}


/* =========================================================
   GENERAL MARKDOWN
========================================================= */

function renderCleanMarkdown(text) {

    if (!text) return "";

    text = stripSourcesFromAnswer(text);

    const lines = text
        .split("\n")
        .map(line => line.trim());

    const output = [];

    let bullets = [];


    function flushBullets() {

        if (bullets.length === 0) {
            return;
        }

        output.push("<ul>");

        bullets.forEach(item => {

            output.push(
                `<li>${renderInlineMarkdown(item)}</li>`
            );

        });

        output.push("</ul>");

        bullets = [];
    }


    for (let line of lines) {

        if (!line) {
            flushBullets();
            continue;
        }

        line = line.replace(
            /\\\*/g,
            "*"
        );


        /*
         * Never render Sources inside the answer.
         */
        if (
            /^#{1,6}\s*sources\s*:?\s*$/i.test(line) ||
            /^sources\s*:?\s*$/i.test(line) ||
            /^\*\*\s*sources\s*\*\*\s*:?\s*$/i.test(line)
        ) {
            break;
        }


        if (/^[-*•]\s+/.test(line)) {

            bullets.push(
                line
                    .replace(
                        /^[-*•]\s+/,
                        ""
                    )
                    .trim()
            );

            continue;
        }


        const inlineBullets =
            splitInlineBullets(line);

        if (
            inlineBullets.length > 1
        ) {

            inlineBullets.forEach(item => {
                bullets.push(item);
            });

            continue;
        }


        flushBullets();


        if (/^#{1,6}\s+/.test(line)) {

            output.push(
                `<h3>${renderInlineMarkdown(
                    line.replace(
                        /^#{1,6}\s+/,
                        ""
                    )
                )}</h3>`
            );

            continue;
        }


        output.push(
            `<p>${renderInlineMarkdown(
                line
            )}</p>`
        );
    }


    flushBullets();

    return output.join("");
}


/* =========================================================
   INLINE MARKDOWN
========================================================= */

function renderInlineMarkdown(text) {

    if (!text) return "";

    let value =
        escapeHtml(text);


    value = value.replace(
        /\*\*(.*?)\*\*/g,
        "<strong>$1</strong>"
    );


    value = value.replace(
        /\*(.*?)\*/g,
        "<em>$1</em>"
    );


    value = value.replace(
        /`(.*?)`/g,
        "<code>$1</code>"
    );


    return value;
}


/* =========================================================
   CLEAN MARKDOWN
========================================================= */

function cleanMarkdownText(text) {

    return String(text || "")
        .replace(/\r/g, "")
        .replace(/\\\*/g, "*")
        .replace(/\\_/g, "_")
        .replace(/\\-/g, "-")
        .trim();
}


/* =========================================================
   COMPARISON
========================================================= */

function renderComparison(text) {

    if (!answer) return;

    answer.innerHTML = `
        <div class="comparison-result">
            ${renderCleanMarkdown(
                cleanMarkdownText(text)
            )}
        </div>
    `;
}


/* =========================================================
   SQL
========================================================= */

function renderSqlResult(data) {

    if (!answer) return;

    answer.innerHTML = `
        <div class="answer-content">
            ${renderCleanMarkdown(
                data.answer || ""
            )}
        </div>
    `;


    if (
        data.sql &&
        sqlBox &&
        sqlDetails
    ) {

        sqlBox.textContent =
            data.sql;

        sqlDetails.classList.remove(
            "hidden"
        );
    }


    const tableRows = normalizeResultRows(data);

    if (tableRows.length > 0) {

        renderTable(
            tableRows
        );

        renderChart(
            tableRows
        );
    }
}


/*
 * Accepts either:
 *   results: [ {col: value}, ... ]
 *   columns: [...], rows: [ [value, ...], ... ]
 */
function normalizeResultRows(data) {

    if (
        Array.isArray(data.results) &&
        data.results.length > 0 &&
        data.results[0] &&
        typeof data.results[0] === "object" &&
        !Array.isArray(data.results[0])
    ) {
        return data.results;
    }

    if (
        Array.isArray(data.columns) &&
        Array.isArray(data.rows)
    ) {

        return data.rows.map(row => {

            if (!Array.isArray(row)) {
                return row;
            }

            const item = {};

            data.columns.forEach((column, index) => {
                item[column] = row[index];
            });

            return item;
        });
    }

    return [];
}


/* =========================================================
   SOURCES
========================================================= */

function renderSources(sourceList) {

    if (!sources) return;


    if (
        !sourceList ||
        sourceList.length === 0
    ) {

        sources.innerHTML = "";

        return;
    }


    const items =
        sourceList.map(source => {

            const title =
                escapeHtml(
                    source.title ||
                    "Source"
                );


            const score =
                typeof source.score === "number"
                    ? source.score.toFixed(3)
                    : "";


            return `
                <div class="source-item">
                    <span>${title}</span>

                    ${
                        score
                            ? `<span class="source-score">
                                · ${score}
                               </span>`
                            : ""
                    }
                </div>
            `;
        });


    sources.innerHTML = `
        <div class="sources-section">
            <h4>Sources</h4>
            ${items.join("")}
        </div>
    `;
}


/* =========================================================
   TABLE
========================================================= */

function renderTable(rows) {

    if (
        !table ||
        !Array.isArray(rows) ||
        rows.length === 0
    ) {
        return;
    }


    const firstRow = rows[0];


    if (
        !firstRow ||
        typeof firstRow !== "object"
    ) {
        return;
    }


    const columns =
        Object.keys(firstRow);


    let html = `
        <div class="table-wrapper">

            <table>

                <thead>
                    <tr>

                        ${columns
                            .map(column =>
                                `<th>
                                    ${escapeHtml(
                                        formatColumnName(
                                            column
                                        )
                                    )}
                                </th>`
                            )
                            .join("")}

                    </tr>
                </thead>

                <tbody>
    `;


    rows.forEach(row => {

        html += "<tr>";


        columns.forEach(column => {

            html += `
                <td>
                    ${escapeHtml(
                        formatValue(
                            row[column]
                        )
                    )}
                </td>
            `;
        });


        html += "</tr>";
    });


    html += `
                </tbody>
            </table>

        </div>
    `;


    table.innerHTML = html;
}


/* =========================================================
   CHART
========================================================= */

function renderChart(rows) {

    if (
        !chart ||
        !Array.isArray(rows) ||
        rows.length === 0
    ) {
        return;
    }


    const firstRow = rows[0];


    if (
        !firstRow ||
        typeof firstRow !== "object"
    ) {
        return;
    }


    const columns =
        Object.keys(firstRow);


    if (columns.length < 2) {
        return;
    }


    const labelColumn =
        columns[0];

    const valueColumn =
        columns[1];


    const values =
        rows.map(row =>
            Number(
                row[valueColumn]
            )
        );


    if (
        values.some(
            value =>
                !Number.isFinite(value)
        )
    ) {
        return;
    }


    const maxValue =
        Math.max(...values);


    if (
        !Number.isFinite(maxValue) ||
        maxValue <= 0
    ) {
        return;
    }


    let html = `
        <div class="chart-section">

            <h4>
                ${escapeHtml(
                    formatColumnName(
                        valueColumn
                    )
                )}
            </h4>
    `;


    rows.forEach(row => {

        const label =
            formatValue(
                row[labelColumn]
            );


        const value =
            Number(
                row[valueColumn]
            );


        const percentage =
            Math.max(
                2,
                (value / maxValue) * 100
            );


        html += `
            <div class="chart-row">

                <div class="chart-label">

                    <span>
                        ${escapeHtml(label)}
                    </span>

                    <strong>
                        ${escapeHtml(
                            formatValue(value)
                        )}
                    </strong>

                </div>


                <div class="chart-bar-track">

                    <div
                        class="chart-bar"
                        style="width: ${percentage}%"
                    ></div>

                </div>

            </div>
        `;
    });


    html += `
        </div>
    `;


    chart.innerHTML = html;
}


/* =========================================================
   FORMATTERS
========================================================= */

function formatColumnName(value) {

    return String(value || "")
        .replace(
            /_/g,
            " "
        )
        .replace(
            /\b\w/g,
            char =>
                char.toUpperCase()
        );
}


function formatValue(value) {

    if (
        value === null ||
        value === undefined
    ) {
        return "—";
    }


    if (
        typeof value === "number"
    ) {

        return value.toLocaleString(
            "en-IN"
        );
    }


    return String(value);
}


function formatIntent(intent) {

    if (!intent) return "";


    const labels = {

        career_roadmap:
            "Career Roadmap",

        job_role_ranking:
            "Job Roles",

        fresher_roles:
            "Fresher Jobs",

        city_ranking:
            "Cities",

        company_ranking:
            "Companies",

        skill_ranking:
            "Skills",

        salary_insight:
            "Salary",

        job_count:
            "Job Count",

        comparison:
            "Comparison",

        general_rag:
            "Market Insight",

        blocked:
            "Blocked",

        out_of_scope:
            "Out of Scope"
    };


    return (
        labels[intent] ||
        intent
            .replace(
                /_/g,
                " "
            )
            .replace(
                /\b\w/g,
                char =>
                    char.toUpperCase()
            )
    );
}


/* =========================================================
   ESCAPE HTML
========================================================= */

function escapeHtml(value) {

    return String(value ?? "")
        .replace(
            /&/g,
            "&amp;"
        )
        .replace(
            /</g,
            "&lt;"
        )
        .replace(
            />/g,
            "&gt;"
        )
        .replace(
            /"/g,
            "&quot;"
        )
        .replace(
            /'/g,
            "&#039;"
        );
}