"""One bounded, owned staging of a deposited PDF for the positioned readers (the original itself is kept by `base_upload`, content-addressed)."""
import secrets
from pathlib import Path


from contextlib import contextmanager


@contextmanager
def staged_pdf(body,data):
    """One owned bounded original, shared by native text and positioned readers."""
    if not isinstance(body,bytes) or not body.startswith(b'%PDF-') or len(body)>32*1024*1024:
        raise ValueError('national original is not a bounded PDF')
    root=Path(data).resolve();folder=root/'local/upload'
    folder.mkdir(parents=True,exist_ok=True)
    if folder.is_symlink() or not folder.resolve().is_relative_to(root):raise ValueError('PDF staging outside the data root')
    path=folder/('aip-reader-'+secrets.token_hex(10)+'.pdf')
    try:
        with path.open('xb') as f:f.write(body)
        yield root,path
    finally:path.unlink(missing_ok=True)
