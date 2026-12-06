# MEMORY.md

<!-- Mini fixture for the adapter's contextual date selection:
     (i) a claim carrying an event date AND a later deadline date --
     the event date must be chosen as verified_at;
     (ii) a claim carrying ONLY a future deadline date -- no
     verified_at may be chosen; the export must come out as
     status stale, with the skipped date and its reason recorded. -->

## Facts
- Laporan kuartal diterbitkan pada 20 Nov 2026; komentar publik ditutup 27 Nov 2026, keputusan user.
- Pendaftaran program dibuka kembali; batas akhir pendaftaran 31 Des 2099, perintah user.
