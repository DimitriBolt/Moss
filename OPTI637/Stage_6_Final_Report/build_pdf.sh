#!/bin/sh
set -eu

project=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT HUP INT TERM

compile() {
    directory=$1
    name=$2
    source=$3
    for pass in 1 2; do
        if ! (cd "$directory" && pdflatex -halt-on-error -interaction=nonstopmode \
                -output-directory="$build" -jobname="$name" "$source" > "$build/build.txt"); then
            cat "$build/build.txt" >&2
            return 1
        fi
    done
    cp "$build/$name.pdf" "$directory/$name.pdf"
}

case "${1:-public}" in
    public)
        compile "$project/Final_Report" Final_Report_Public Final_Report.tex
        compile "$project/Final_Presentation" Final_Presentation_Public Final_Presentation.tex
        ;;
    university)
        compile "$project/University_Local" Final_Report_University \
            '\def\UniversityVersion{1}\input{../Final_Report/Final_Report.tex}'
        compile "$project/University_Local" Final_Presentation_University \
            '\def\UniversityVersion{1}\input{../Final_Presentation/Final_Presentation.tex}'
        ;;
    *)
        printf '%s\n' 'Usage: sh build_pdf.sh [public|university]' >&2
        exit 2
        ;;
esac
