//! L'empreinte des sources du module (FNV-1a 64 bits sur core.rs, fra.rs et lib.rs, dans cet ordre), gravée dans le module :
//! tools/route_engine/rust_core.py calcule la même sur les fichiers du dépôt et ne se sert pas d'un module construit depuis d'autres sources.
//! Le texte est haché les fins de ligne ramenées à LF (chaque paire CR LF devient LF ; un CR seul reste) : git garde ces fichiers en LF et une
//! extraction Windows (core.autocrlf) les écrit en CRLF ; un module construit depuis les octets du commit sert donc sur les deux.
//! Une empreinte de correspondance, pas de sécurité : aucune dépendance.
const SOURCES: [&str; 3] = ["../src/core.rs", "../src/fra.rs", "src/lib.rs"];

fn main() {
    let mut h: u64 = 0xcbf29ce484222325;
    for path in SOURCES {
        println!("cargo:rerun-if-changed={path}");
        let bytes = std::fs::read(path).expect("source du module illisible");
        for (i, &b) in bytes.iter().enumerate() {
            if b == b'\r' && bytes.get(i + 1) == Some(&b'\n') { continue; }      // CR LF compte comme LF
            h ^= b as u64; h = h.wrapping_mul(0x100000001b3);
        }
    }
    println!("cargo:rustc-env=ROUTE_CORE_SOURCES={h:016x}");
}
