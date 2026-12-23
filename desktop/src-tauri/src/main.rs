// Desktop shell of the SOG Pilote application: one window showing the staged site (../web, see ../stage_web.py),
// embedded in the executable at build time.
// The page gets no native access: no command, no plugin, no capability file (`stage_web.py check-conf` keeps it so).
// Data are reached by the page itself, through the frame's data layer (frame/SPEC.md, section 2.6); nothing is bundled.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("the application could not start");
}
