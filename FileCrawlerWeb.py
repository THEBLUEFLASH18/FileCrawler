#!/usr/bin/env python
# File Name: FileCrawlerWeb.py
# Description: Simple web GUI for FileCrawler searches (Flask).

from flask import Flask, render_template, request

import FileCrawler as crawler

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    status = ""
    error = ""
    output_text = ""
    directory = ""
    keywords_raw = ""

    if request.method == "POST":
        directory = request.form.get("directory", "").strip()
        keywords_raw = request.form.get("keywords", "").strip()

        if not directory:
            error = "Please choose a directory."
        elif not keywords_raw:
            error = "Please enter at least one keyword."
        else:
            keywords = [k.strip() for k in keywords_raw.split("--") if k.strip()]
            output_text = crawler.run_search_to_string(directory, keywords)
            if output_text is None:
                error = "Search failed. Check the terminal for details."
            else:
                status = "Done. Results displayed below."

    return render_template(
        "index.html",
        status=status,
        error=error,
        output_text=output_text,
        directory=directory,
        keywords_raw=keywords_raw,
        pdf_supported=crawler.PDF_SUPPORTED,
    )


if __name__ == "__main__":
    app.run(debug=True)
