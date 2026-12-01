import java.awt.BorderLayout;
import java.awt.Button;
import java.awt.Checkbox;
import java.awt.EventQueue;
import java.awt.FileDialog;
import java.awt.Font;
import java.awt.Frame;
import java.awt.GridLayout;
import java.awt.Label;
import java.awt.List;
import java.awt.Panel;
import java.awt.TextArea;
import java.awt.TextField;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.awt.event.ItemEvent;
import java.awt.event.ItemListener;
import java.awt.event.WindowAdapter;
import java.awt.event.WindowEvent;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.FilenameFilter;
import java.io.InputStreamReader;
import java.util.Arrays;
import java.util.Properties;
import java.util.Vector;

/**
 * A window on the PAS5500 workstation's job compile. Job texts are listed from any folder
 * (default /scratch, where files arrive and the only directory the stepper mounts); the
 * selected ones are compiled into the jobs folder (default /scratch, where the stepper finds
 * them), which the right-hand list shows. All the work is done by the asmlimport shell script
 * beside the jar (system property asml.tools, set by the asmlimport-gui launcher; it hides
 * pas_recipe_import's ~/user_data staging); this window lists files and shows the script's
 * output. The two folders are remembered in ~/.asmlimport-gui.
 *
 * <p>Written for the workstation's Java 1.3.1: AWT only, no generics, no for-each, no
 * StringBuilder, no String.format or contains. build.sh compiles it with -source/-target 1.3.
 */
public class AsmlImportGui extends Frame {

    private final File home = new File(System.getProperty("user.home"));
    private final File prefs = new File(home, ".asmlimport-gui");
    private final String scratch = System.getProperty("asml.scratch", "/scratch");
    private final String script = new File(System.getProperty("asml.tools", "."), "asmlimport").getAbsolutePath();

    private final TextField srcDir = new TextField(40);
    private final TextField dstDir = new TextField(40);
    private final TextField jobName = new TextField(24);
    private final List texts = new List(18, true);
    private final List jobs = new List(18, true);
    private final Checkbox force = new Checkbox("Replace jobs already in the jobs folder", false);
    private final TextArea log = new TextArea("", 16, 100, TextArea.SCROLLBARS_VERTICAL_ONLY);
    private final Vector buttons = new Vector();
    private String[] textNames = new String[0];
    private String[] textFiles = new String[0];      // the file names, extension as found
    private String[] jobNames = new String[0];

    public AsmlImportGui() {
        super("ASML job compile (pas_recipe_import)");
        Font mono = new Font("Monospaced", Font.PLAIN, 12);
        texts.setFont(mono);
        jobs.setFont(mono);
        log.setFont(mono);
        log.setEditable(false);
        loadPrefs();
        ActionListener reload = new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                savePrefs();
                refresh();
            }
        };
        srcDir.addActionListener(reload);       // Enter in a folder field
        dstDir.addActionListener(reload);

        Panel folders = new Panel(new GridLayout(2, 1));
        folders.add(folderRow("Job texts folder:      ", srcDir, "Choose the job texts folder"));
        folders.add(folderRow("Put compiled jobs in:", dstDir, "Choose where compiled jobs go"));
        texts.addItemListener(new ItemListener() {
            public void itemStateChanged(ItemEvent e) {
                nameFromSelection();
            }
        });

        Panel left = new Panel(new BorderLayout());
        left.add(new Label("Job texts   (* = a job of that name is in the jobs folder)"), BorderLayout.NORTH);
        left.add(texts, BorderLayout.CENTER);
        Panel lb = new Panel(new GridLayout(0, 1));
        Panel nameRow = new Panel(new BorderLayout(4, 0));
        nameRow.add(new Label("Job name (one text selected):"), BorderLayout.WEST);
        nameRow.add(jobName, BorderLayout.CENTER);
        lb.add(nameRow);
        lb.add(force);
        Panel lbb = new Panel(new GridLayout(1, 0));
        lbb.add(button("Select all", new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                for (int i = 0; i < texts.getItemCount(); i++) {
                    texts.select(i);
                }
            }
        }));
        lbb.add(button("Compile selected", new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                compile();
            }
        }));
        lb.add(lbb);
        left.add(lb, BorderLayout.SOUTH);

        Panel right = new Panel(new BorderLayout());
        right.add(new Label("Compiled jobs in the jobs folder (files other than .txt)"), BorderLayout.NORTH);
        right.add(jobs, BorderLayout.CENTER);

        Panel lists = new Panel(new GridLayout(1, 2, 8, 0));
        lists.add(left);
        lists.add(right);

        Panel bottom = new Panel(new BorderLayout());
        Panel bb = new Panel(new GridLayout(1, 0));
        bb.add(button("Refresh", reload));
        bb.add(button("ER log (last 30 lines)", new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                run(new String[] {"-e", "30"});
            }
        }));
        bb.add(button("Clear output", new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                log.setText("");
            }
        }));
        bottom.add(bb, BorderLayout.NORTH);
        bottom.add(log, BorderLayout.CENTER);

        setLayout(new BorderLayout(0, 6));
        add(folders, BorderLayout.NORTH);
        add(lists, BorderLayout.CENTER);
        add(bottom, BorderLayout.SOUTH);
        addWindowListener(new WindowAdapter() {
            public void windowClosing(WindowEvent e) {
                savePrefs();
                System.exit(0);
            }
        });
        refresh();
        say("Compiles the selected texts into the jobs folder with " + script + ".\n"
                + "Type a folder and press Enter, or Choose... (pick any file in the folder).\n"
                + "A compiled job is named after its text; with one text selected, Job name renames it.\n");
        pack();
    }

    private Panel folderRow(String label, final TextField field, final String title) {
        Panel p = new Panel(new BorderLayout(4, 0));
        p.add(new Label(label), BorderLayout.WEST);
        p.add(field, BorderLayout.CENTER);
        p.add(button("Choose...", new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                choose(field, title, field == dstDir);
            }
        }), BorderLayout.EAST);
        return p;
    }

    /**
     * AWT has no folder chooser: pick any file in the folder and keep its directory. For the
     * jobs folder, a name typed that is not a file there becomes the job name.
     */
    private void choose(TextField field, String title, boolean jobs) {
        FileDialog d = new FileDialog(this, title + (jobs ? " (pick a file in it, or type the job name)"
                : " (pick any file in it)"), jobs ? FileDialog.SAVE : FileDialog.LOAD);
        d.setDirectory(field.getText());
        d.setVisible(true);
        String dir = d.getDirectory();
        String file = d.getFile();
        if (dir != null && file != null) {
            if (dir.length() > 1 && dir.endsWith(File.separator)) {
                dir = dir.substring(0, dir.length() - 1);
            }
            field.setText(dir);
            if (jobs && file.length() > 0 && !new File(dir, file).exists()) {
                jobName.setText(file);
                say("Job name set to " + file + " (used when one text is selected).\n");
            }
            savePrefs();
            refresh();
        }
    }

    private void loadPrefs() {
        Properties p = new Properties();
        try {
            FileInputStream f = new FileInputStream(prefs);
            p.load(f);
            f.close();
        } catch (Exception e) {
            // first run: defaults
        }
        srcDir.setText(p.getProperty("texts", scratch));
        dstDir.setText(p.getProperty("jobs", scratch));
    }

    private void savePrefs() {
        Properties p = new Properties();
        p.put("texts", srcDir.getText().trim());
        p.put("jobs", dstDir.getText().trim());
        try {
            FileOutputStream f = new FileOutputStream(prefs);
            p.store(f, "asmlimport-gui folders");
            f.close();
        } catch (Exception e) {
            say("could not save " + prefs + ": " + e + "\n");
        }
    }

    private File src() {
        return new File(srcDir.getText().trim());
    }

    private File dst() {
        return new File(dstDir.getText().trim());
    }

    private Button button(String label, ActionListener a) {
        Button b = new Button(label);
        b.addActionListener(a);
        buttons.addElement(b);
        return b;
    }

    /** Files in dir ending in suffix, any case, sorted; with the suffix if keep. */
    private static String[] names(File dir, final String suffix, boolean keep) {
        String[] n = dir.list(new FilenameFilter() {
            public boolean accept(File d, String name) {
                return name.toLowerCase().endsWith(suffix) && new File(d, name).isFile();
            }
        });
        if (n == null) {
            return new String[0];
        }
        Arrays.sort(n);
        if (!keep) {
            for (int i = 0; i < n.length; i++) {
                n[i] = n[i].substring(0, n[i].length() - suffix.length());
            }
        }
        return n;
    }

    private void nameFromSelection() {
        int[] sel = texts.getSelectedIndexes();
        jobName.setText(sel.length == 1 ? textNames[sel[0]] : "");
    }

    private void refresh() {
        File s = src(), d = dst();
        if (!s.isDirectory()) {
            say("no folder " + s + "\n");
        }
        if (!d.isDirectory()) {
            say("no folder " + d + "\n");
        }
        textFiles = names(s, ".txt", true);
        textNames = names(s, ".txt", false);
        if (s.isDirectory() && textFiles.length == 0) {
            String[] all = names(s, "", true);
            StringBuffer b = new StringBuffer("No .txt files in " + s + "; it has " + all.length + " file(s)");
            for (int i = 0; i < all.length && i < 12; i++) {
                b.append(i == 0 ? ": " : ", ").append(all[i]);
            }
            say(b.append(all.length > 12 ? ", ...\n" : "\n").toString());
        }
        texts.removeAll();
        for (int i = 0; i < textNames.length; i++) {
            String j = textNames[i];
            texts.add((new File(d, j).isFile() ? "* " : "  ") + j);
        }
        // the jobs folder: every file but the texts and dot files
        String[] all = names(d, "", true);
        Vector v = new Vector();
        for (int i = 0; i < all.length; i++) {
            if (!all[i].startsWith(".") && !all[i].toLowerCase().endsWith(".txt")) {
                v.addElement(all[i]);
            }
        }
        jobs.removeAll();
        for (int i = 0; i < v.size(); i++) {
            String j = (String) v.elementAt(i);
            jobs.add(j + "   " + new File(d, j).length() + " bytes");
        }
    }

    /** A path as the script wants it (forward slashes; only matters when tested on Windows). */
    private static String path(File f) {
        return f.getAbsolutePath().replace(File.separatorChar, '/');
    }

    private void compile() {
        int[] sel = texts.getSelectedIndexes();
        if (sel.length == 0) {
            say("Select one or more job texts first.\n");
            return;
        }
        File d = dst();
        if (!d.isDirectory()) {
            say("The jobs folder " + d + " does not exist.\n");
            return;
        }
        Vector args = new Vector();
        args.addElement("-o");
        args.addElement(path(d));
        if (force.getState()) {
            args.addElement("-f");
        }
        String n = jobName.getText().trim();
        if (sel.length == 1 && n.length() > 0 && !n.equals(textNames[sel[0]])) {
            if (n.indexOf('/') >= 0) {
                say("Job name is a name, not a path: the folder is Put compiled jobs in.\n");
                return;
            }
            args.addElement("-n");
            args.addElement(n);
        }
        for (int i = 0; i < sel.length; i++) {
            args.addElement(path(new File(src(), textFiles[sel[i]])));
        }
        run(toArray(args));
    }

    private static String[] toArray(Vector v) {
        String[] a = new String[v.size()];
        v.copyInto(a);
        return a;
    }

    private void setButtons(boolean on) {
        for (int i = 0; i < buttons.size(); i++) {
            ((Button) buttons.elementAt(i)).setEnabled(on);
        }
    }

    /** Runs asmlimport with {@code args} from ~ on a worker thread, its output into the log. */
    private void run(String[] args) {
        final String[] cmd = new String[args.length + 2];
        cmd[0] = System.getProperty("asml.sh", "/bin/sh");
        cmd[1] = script;
        System.arraycopy(args, 0, cmd, 2, args.length);
        StringBuffer line = new StringBuffer("\n$ asmlimport");
        for (int i = 0; i < args.length; i++) {
            line.append(' ').append(args[i]);
        }
        say(line.append('\n').toString());
        setButtons(false);
        new Thread() {
            public void run() {
                try {
                    Process p = Runtime.getRuntime().exec(cmd, null, home);
                    p.getOutputStream().close();
                    BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream()));
                    String s;
                    while ((s = r.readLine()) != null) {
                        later(s + "\n");
                    }
                    int rc = p.waitFor();
                    later(rc == 0 ? "[done]\n" : "[done, exit status " + rc + ": see FAILED above]\n");
                } catch (Exception e) {
                    later("could not run " + cmd[1] + ": " + e + "\n");
                }
                EventQueue.invokeLater(new Runnable() {
                    public void run() {
                        refresh();
                        setButtons(true);
                    }
                });
            }
        }.start();
    }

    private void later(final String s) {
        EventQueue.invokeLater(new Runnable() {
            public void run() {
                say(s);
            }
        });
    }

    private void say(String s) {
        log.append(s);
    }

    public static void main(String[] args) {
        new AsmlImportGui().setVisible(true);
    }
}
