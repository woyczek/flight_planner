**Tutoriels · Tutorials · Anleitungen · Tutoriales**

| | Français | English | Deutsch | Español |
| --- | --- | --- | --- | --- |
| Windows · `.msi` | [Installer, mettre à jour](@repo@/blob/v@version@/docs/tutorial/installation.windows.fr.md) | [Install, update](@repo@/blob/v@version@/docs/tutorial/installation.windows.en.md) | [Installieren, aktualisieren](@repo@/blob/v@version@/docs/tutorial/installation.windows.de.md) | [Instalar, actualizar](@repo@/blob/v@version@/docs/tutorial/installation.windows.es.md) |
| Linux · `.deb`, `.rpm` | [Installer, mettre à jour](@repo@/blob/v@version@/docs/tutorial/installation.linux.fr.md) | [Install, update](@repo@/blob/v@version@/docs/tutorial/installation.linux.en.md) | [Installieren, aktualisieren](@repo@/blob/v@version@/docs/tutorial/installation.linux.de.md) | [Instalar, actualizar](@repo@/blob/v@version@/docs/tutorial/installation.linux.es.md) |
| Archive `.zip` · Windows | [Installer](@repo@/blob/v@version@/docs/tutorial/installation.fr.md) | [Install](@repo@/blob/v@version@/docs/tutorial/installation.en.md) | [Installieren](@repo@/blob/v@version@/docs/tutorial/installation.de.md) | [Instalar](@repo@/blob/v@version@/docs/tutorial/installation.es.md) |
| Archive `.zip` · macOS, Linux | [Installer](@repo@/blob/v@version@/docs/tutorial/installation.mac-linux.fr.md) | [Install](@repo@/blob/v@version@/docs/tutorial/installation.mac-linux.en.md) | [Installieren](@repo@/blob/v@version@/docs/tutorial/installation.mac-linux.de.md) | [Instalar](@repo@/blob/v@version@/docs/tutorial/installation.mac-linux.es.md) |
| Archive `.zip` · Windows | [Mettre à jour](@repo@/blob/v@version@/docs/tutorial/update.fr.md) | [Update](@repo@/blob/v@version@/docs/tutorial/update.en.md) | [Aktualisieren](@repo@/blob/v@version@/docs/tutorial/update.de.md) | [Actualizar](@repo@/blob/v@version@/docs/tutorial/update.es.md) |
| Archive `.zip` · macOS, Linux | [Mettre à jour](@repo@/blob/v@version@/docs/tutorial/update.mac-linux.fr.md) | [Update](@repo@/blob/v@version@/docs/tutorial/update.mac-linux.en.md) | [Aktualisieren](@repo@/blob/v@version@/docs/tutorial/update.mac-linux.de.md) | [Actualizar](@repo@/blob/v@version@/docs/tutorial/update.mac-linux.es.md) |

---

## Quel fichier prendre ?

**Sous Windows ou sous Linux, prenez l’installeur de votre système. Sous macOS, prenez l’archive.**

| Votre ordinateur | Fichier | Tutoriel |
| --- | --- | --- |
| Windows | `sog-suite-@version@-windows.msi` | [Installer la suite sous Windows avec l’installeur](@repo@/blob/v@version@/docs/tutorial/installation.windows.fr.md) |
| Linux : Debian, Ubuntu, Linux Mint et les systèmes qui installent avec `apt` | `sog-suite_@version@_amd64.deb` | [Installer la suite sous Linux avec un paquet](@repo@/blob/v@version@/docs/tutorial/installation.linux.fr.md) |
| Linux : Fedora et les systèmes qui installent avec `dnf` | `sog-suite-@version@-1.x86_64.rpm` | [Installer la suite sous Linux avec un paquet](@repo@/blob/v@version@/docs/tutorial/installation.linux.fr.md) |
@macos@
| macOS, Linux sur processeur Arm, ou si vous ne voulez rien installer | `xplane-web-suite-@version@.zip` | [Installer la suite sous Mac ou Linux](@repo@/blob/v@version@/docs/tutorial/installation.mac-linux.fr.md) ; [sous Windows, pas à pas](@repo@/blob/v@version@/docs/tutorial/installation.fr.md) |

@macos@

**Les installeurs ne sont pas signés.** Une signature prouverait qui a fait le fichier ; ici, rien ne le prouve à votre place. Ils ont été installés, démarrés et retirés par des machines d’essai, sans personne devant l’écran. Aucun testeur n’a encore suivi leurs tutoriels sur son propre ordinateur : personne n’a encore cliqué dans les fenêtres de l’installeur Windows, ni sur une ligne du menu sous Linux.

Windows peut donc vous demander une confirmation quand vous ouvrez le fichier `.msi`. N’ouvrez un installeur que si vous l’avez pris sur cette page.

Sous macOS, il n’y a pas encore de paquet d’installation : la suite s’y prend par l’archive.

Les installeurs Windows et Linux contiennent un module compilé qui rend le calcul des routes plus rapide, pour les ordinateurs à processeur Intel ou AMD 64 bits. C’est un fichier compilé non signé : un antivirus peut le retenir. Sans lui, la suite calcule les mêmes routes, plus lentement. Sous macOS, les routes se calculent sans ce module.

Avec l’archive, sous Windows ou sous Linux, ce module se prend à part. Dans la suite, ouvrez Données, « Moteur de route » : le fichier à prendre y est nommé, et c’est là qu’il se donne.

**Points FRA.** Quand un vol aux instruments en a besoin, la suite télécharge elle-même, une fois par cycle AIRAC, le fichier des points FRA (l’espace de route libre) sur le site d’EUROCONTROL. Ce téléchargement n’a jamais été joué contre le vrai site. S’il échoue, la suite n’essaie plus d’elle-même avant le cycle suivant ; vous pouvez toujours importer le fichier à la main : dans Données, ligne « Route (RAD, points FRA) », « Importer de Téléchargements ».

**SIGMET.** Dans Carburant, les SIGMET d’un vol se lisent d’office dès que le vol a une route, au plus toutes les 30 minutes. Cette lecture automatique n’a jamais été jouée contre le vrai site. Si elle échoue, « Lire la météo des terrains » les lit toujours.

**Manuel.** Le manuel de la suite existe en français, en anglais, en allemand et en espagnol. Un chapitre, la Carte, n’est pas encore à jour en anglais, en allemand et en espagnol : pour ce chapitre, lisez le français.

**Vous utilisiez déjà la suite depuis un fichier `.zip` ?** La suite installée par un installeur démarre vide, comme à une première installation : elle ne reprend rien de votre dossier dézippé, et elle n’y touche pas. Votre dossier reste utilisable tel qu’il est. Pour garder ce que vous y avez, restez sur l’archive et suivez le tutoriel de mise à jour de votre système (tableau du haut).

| Fichier | Pour qui, pour quoi |
| --- | --- |
| `xplane-web-suite-@version@.zip` | **L’archive.** La suite complète, la même pour Windows, macOS et Linux : les applications Pilote et Compagnie, et le lanceur qui les ouvre dans votre navigateur. |
| les deux fichiers `route-core-@version@-` … `.zip` | Le module compilé du calcul des routes, pour la suite prise en archive sous Windows ou sous Linux (processeur Intel ou AMD 64 bits). Les installeurs le contiennent déjà. |
| `dispos-module-@version@.zip` | Les responsables du site d’une compagnie : le module des disponibilités seul, à intégrer dans leur site. Inutile pour voler. |
| les fichiers `.sha256` | Pour vérifier qu’un téléchargement est intact. Les empreintes des installeurs sont écrites plus bas sur cette page, sous « Integrity ». |
| `xplane-web-suite-@version@.contents.txt` | La liste de chaque fichier des deux paquets, avec sa taille et son empreinte. |
| « Source code » (zip, tar.gz) | Ajoutés par GitHub : les sources brutes. Ce n’est pas la suite, elles ne démarrent pas. |

Il n’y a pas encore d’application pour téléphone : sur un téléphone ou une tablette, la suite s’ouvre dans le navigateur, reliée à votre ordinateur par un code.

- **Présentation, et essai dans le navigateur sans rien installer** : <@site@>
- **Ce qui change dans cette version** : [notes de version](@repo@/blob/v@version@/docs/VERSION.md) (en anglais)
- **Le projet et son code source** : <@repo@>

*Pour la simulation de vol seulement. Rien ici ne sert à préparer ou à conduire un vol réel.*

---

## Which file should I take?

**On Windows or Linux, take the installer for your system. On macOS, take the archive.**

| Your computer | File | Tutorial |
| --- | --- | --- |
| Windows | `sog-suite-@version@-windows.msi` | [Install the suite on Windows with the installer](@repo@/blob/v@version@/docs/tutorial/installation.windows.en.md) |
| Linux: Debian, Ubuntu, Linux Mint and the systems that install with `apt` | `sog-suite_@version@_amd64.deb` | [Install the suite on Linux with a package](@repo@/blob/v@version@/docs/tutorial/installation.linux.en.md) |
| Linux: Fedora and the systems that install with `dnf` | `sog-suite-@version@-1.x86_64.rpm` | [Install the suite on Linux with a package](@repo@/blob/v@version@/docs/tutorial/installation.linux.en.md) |
@macos@
| macOS, Linux on an Arm processor, or if you do not want to install anything | `xplane-web-suite-@version@.zip` | [Install the suite on Mac or Linux](@repo@/blob/v@version@/docs/tutorial/installation.mac-linux.en.md); [on Windows, step by step](@repo@/blob/v@version@/docs/tutorial/installation.en.md) |

@macos@

**The installers are not signed.** A signature would prove who made the file; here, nothing proves it for you. They have been installed, started and removed by test machines, with nobody in front of the screen. No tester has followed their tutorials on their own computer yet: nobody has clicked in the windows of the Windows installer yet, nor on a line of the menu on Linux.

Windows may therefore ask you for a confirmation when you open the `.msi` file. Open an installer only if you took it from this page.

On macOS, there is no installation package yet: there, the suite is taken as the archive.

The Windows and Linux installers hold a compiled module that makes route calculation faster, for computers with a 64-bit Intel or AMD processor. It is a compiled file that is not signed: an antivirus may hold it back. Without it, the suite calculates the same routes, more slowly. On macOS, routes are calculated without this module.

With the archive, on Windows or Linux, this module is taken separately. In the suite, open Data, “Route engine”: the file to take is named there, and that is where you give it.

**FRA points.** When an instrument flight needs it, the suite downloads by itself, once per AIRAC cycle, the file of the FRA points (free route airspace) from the EUROCONTROL website. This download has never been run against the real site. If it fails, the suite does not try again by itself before the next cycle; you can always import the file by hand: in Data, row “Route (RAD, FRA points)”, “Import from Downloads”.

**SIGMET.** In Fuel, the SIGMETs of a flight are read automatically as soon as the flight has a route, at most every 30 minutes. This automatic reading has never been run against the real site. If it fails, “Read the aerodromes’ weather” still reads them.

**Manual.** The manual of the suite exists in French, English, German and Spanish. One chapter, the Map, is not up to date yet in English, German and Spanish: for that chapter, read the French.

**Were you already using the suite from a `.zip` file?** The suite installed by an installer starts empty, as at a first installation: it takes nothing from your unzipped folder, and it does not touch it. Your folder stays usable as it is. To keep what you have in it, stay with the archive and follow the update tutorial for your system (table at the top).

| File | For whom, for what |
| --- | --- |
| `xplane-web-suite-@version@.zip` | **The archive.** The whole suite, the same for Windows, macOS and Linux: the Pilot and Company applications, and the launcher that opens them in your browser. |
| the two `route-core-@version@-` … `.zip` files | The compiled module of route calculation, for the suite taken as the archive on Windows or Linux (64-bit Intel or AMD processor). The installers already hold it. |
| `dispos-module-@version@.zip` | Whoever runs the website of a company: the availability module alone, to embed in their site. Of no use for flying. |
| the `.sha256` files | To check that a download is intact. The digests of the installers are written further down this page, under “Integrity”. |
| `xplane-web-suite-@version@.contents.txt` | The list of every file of both packages, with its size and digest. |
| “Source code” (zip, tar.gz) | Added by GitHub: the raw sources. They are not the suite and will not start. |

There is no phone application yet: on a phone or a tablet, the suite opens in the browser, linked to your computer by a code.

- **Overview, and a try in the browser with nothing to install**: <@site@>
- **What changes in this version**: [release notes](@repo@/blob/v@version@/docs/VERSION.md)
- **The project and its source code**: <@repo@>

*For flight simulation only. Nothing here is meant to prepare or conduct a real flight.*
