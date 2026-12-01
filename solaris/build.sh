#!/bin/bash
# Builds the Solaris bundle on the laptop: AsmlImportGui compiled for Java 1.3 (the PAS5500
# workstation has 1.3.1_10) with JDK 8, the last javac that still targets 1.3, then
#   dist/asml-solaris/{asmlimport, asmlimport-gui, asmlimport.jar, README.txt}
#   dist/asml-solaris.tar      (plain tar: Solaris tar unpacks it, no gzip needed)
#
#   solaris/build.sh            (from anywhere; JDK8=/path/to/jdk1.8 to pick another JDK 8)
set -eu
S=$(cd "$(dirname "$0")" && pwd)
JDK8=${JDK8:-"/c/Program Files/Java/jdk1.8.0_111"}
D=$S/dist/asml-solaris
rm -rf "$S/dist"; mkdir -p "$D/classes"
"$JDK8/bin/javac" -nowarn -source 1.3 -target 1.3 -encoding US-ASCII -d "$D/classes" "$S/src/AsmlImportGui.java" 2>&1 \
    | grep -v "bootstrap class path\|^1 warning\|^warning: \[options\]\|source value 1.3\|target value 1.3\|suppress further warnings" || true
[ -f "$D/classes/AsmlImportGui.class" ] || { echo "compile failed"; exit 1; }
(cd "$D/classes" && "$JDK8/bin/jar" cf0 ../asmlimport.jar *.class)
rm -rf "$D/classes"
cp "$S/asmlimport" "$S/asmlimport-gui" "$S/README.txt" "$D/"
chmod +x "$D/asmlimport" "$D/asmlimport-gui"
(cd "$S/dist" && tar cf asml-solaris.tar asml-solaris)
echo "built $S/dist/asml-solaris.tar"
