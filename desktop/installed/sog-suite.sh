#!/bin/sh
# SOG suite, installed by a package (.deb or .rpm): the command of the menu entries. It starts the launcher of the
# installed suite, which finds its Python (3.11 at least, the package depends on it) and opens the page in the browser.
# Nothing else is done here: no file is written, no setting is changed, nothing is downloaded.
exec /bin/sh /opt/sog-suite/lancer.sh "$@"
