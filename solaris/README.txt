asml-solaris: compile asml job texts on the PAS5500 workstation
================================================================
asmlimport      the command (Bourne sh)
asmlimport-gui  the window (Java 1.3, AWT); it runs asmlimport and shows its output
asmlimport.jar  the window's classes

Job texts can be anywhere. The stepper reads jobs only from /scratch (the one directory it
mounts), which is also where files arrive, so /scratch is the window's default for both.

Once
    cd ~
    tar xf asml-solaris.tar          (makes ~/asml-solaris; unpacking a newer one overwrites it)

The window
    ~/asml-solaris/asmlimport-gui &

    Job texts folder        where the .txt files are (left list)
    Put compiled jobs in    where the compiled jobs go (right list)
    Job name                with one text selected: the compiled job's name (default its text's)
    Type a folder and press Enter, or Choose... and pick any file in it.

The command - from any directory, paths relative to where you are:
    ~/asml-solaris/asmlimport myjob.txt               compile; the job goes beside the text
    ~/asml-solaris/asmlimport myjob_*deg.txt          a whole set
    ~/asml-solaris/asmlimport -s ../jobs/myjob.txt    beside the text, and a copy in /scratch
    ~/asml-solaris/asmlimport -o /scratch myjob.txt   into /scratch only
    ~/asml-solaris/asmlimport -n myName myjob.txt     name the compiled job myName
    ~/asml-solaris/asmlimport -f myjob.txt            replace a compiled job already there
    ~/asml-solaris/asmlimport -v myjob.txt            the importer's output and ER lines too
    ~/asml-solaris/asmlimport -e 40                   last 40 lines of the ER log

One line per job: OK (and where it went), SKIPPED or FAILED; the last line counts them. A failed
job also shows pas_recipe_import's output and the lines it added to ~/ER/ER_event_log (-v shows
them for every job). "ascii job creator ended, status 0" is its normal end; a non-zero status, an
error/fail line, or no compiled job is FAILED.

Behind the scenes pas_recipe_import only works in ~/user_data (bare names, from ~), so each text
is copied there under a temp name (asmlimport_<pid>_<n>.txt), compiled, and the job copied out;
the temp files are deleted after each job, also on a failure or Ctrl-C. Nothing of yours in
~/user_data is overwritten.
Tip: an alias in ~/.profile or ~/.cshrc saves typing the path, e.g.  alias ai ~/asml-solaris/asmlimport
If java is not the 1.3.1 on PATH:  JAVA=/path/to/bin/java ~/asml-solaris/asmlimport-gui &
