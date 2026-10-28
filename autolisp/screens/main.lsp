;; ---------------------------------------------------------------------------
;; c:H566 opens one of three pages from hoang_566.dcl: Ly trinh, Ve hinh, Tinh KL.
;; They share one station selection, radius and X distance; multi-layer fields
;; show a count and open one modal layer list. Values stay in memory and in
;; H566_GUI_SETTINGS_V1 after the dialog closes.
;; APPLOAD this file in a drawing you opened yourself, then run H566.
;; The command never opens a drawing and never writes a drawing to disk.
;; The dialog is C:/h566/hoang_566.dcl, else a findfile of the dcl name, or the lisp APPLOAD stored for this product.
;; ponytail: the three pages are three dialogs over the same globals. This command draws nothing.
;; ---------------------------------------------------------------------------

(defun gui-path (/ lsp dcl key prof n raw hit)
  (setq dcl (findfile "C:/h566/hoang_566.dcl"))
  (if dcl
    dcl
    (progn
  (setq lsp (findfile "hoang_566.lsp"))
  (if lsp
    (setq dcl (findfile (strcat (vl-filename-directory lsp) "/hoang_566.dcl")))
  )
  (if (null dcl)
    (setq dcl (findfile "hoang_566.dcl"))
  )
  (if dcl
    dcl
    (progn
      (setq key (vlax-product-key))
      (setq prof (getvar "CPROFILE"))
      (if (and key prof)
        (progn
          (setq key (strcat "HKEY_CURRENT_USER\\" key "\\Profiles\\" prof "\\Dialogs\\Appload\\History"))
          (setq n 0)
          (setq hit nil)
          (setq raw (vl-registry-read key (strcat "File" (itoa n))))
          (while (and raw (null hit))
            (if (and
                  (= (type raw) 'STR)
                  (= (strcase (vl-filename-base raw)) "HOANG_566")
                  (vl-filename-extension raw)
                  (= (strcase (vl-filename-extension raw)) ".LSP")
                  (setq hit (findfile raw))
                )
              T
              (progn
                (setq n (1+ n))
                (setq raw (vl-registry-read key (strcat "File" (itoa n))))
              )
            )
          )
          (if hit
            (findfile (strcat (vl-filename-directory hit) "/hoang_566.dcl"))
          )
        )
      )
    )
  )
    )
  )
)

;; tb-noi-lab is the nối nét thấp row. The string is the saved layer-list key.
(defun tb-noi-lab () "Nối nét thấp")

;; One literal request per callback keeps field names out of executable text.
(defun gui-request (page field act)
  (setq *GUI-REQ* (list page field act))
  (done_dialog 5)
)

(defun gui-page (page)
  (if (member page (list "station" "pld" "kl"))
    (setq *GUI-PAGE* page)
  )
  (setq *GUI-REQ* nil)
  (done_dialog 4)
)

(defun gui-tabs ()
  (action_tile "tab_station" "(gui-page \"station\")")
  (action_tile "tab_pld" "(gui-page \"pld\")")
  (action_tile "tab_kl" "(gui-page \"kl\")")
  (action_tile "clear_all" "(gui-request \"\" \"\" \"clear\")")
  (action_tile "close" "(done_dialog 0)")
)

(defun gui-show (/ path id rc dlg)
  (gui-seed)
  (gui-mig-classify)
  (setq path (gui-path))
  (if (null path)
    (progn
      (princ "\nKhông thấy hoang_566.dcl. H566 dừng.")
      0
    )
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        (progn
          (princ "\nKhông mở được hộp thoại. H566 dừng.")
          0
        )
        (progn
          (setq dlg (cond
                      ( (= *GUI-PAGE* "station") "station_gui" )
                      ( (= *GUI-PAGE* "kl") "lt_gui" )
                      ( T "kcs_gui" )))
          (if (not (new_dialog dlg id))
            (progn
              (unload_dialog id)
              (princ "\nKhông mở được hộp thoại. H566 dừng.")
              0
            )
            (progn
              (cond
                ( (= *GUI-PAGE* "station") (station-gui-fill) (station-gui-actions) )
                ( (= *GUI-PAGE* "kl") (lt-gui-fill) (lt-gui-actions) )
                ( T (gui-fill) (gui-actions) )
              )
              (setq rc (start_dialog))
              (unload_dialog id)
              rc
            )
          )
        )
      )
    )
  )
)

(defun gui-src (lab / row)
  (setq row (assoc lab *GUI-ROWS*))
  (if (and row (= (type (cdr row)) 'ENAME) (cp-source-visible-p (cdr row)))
    (cdr row) nil)
)

(defun c:H566 (/ rc req)
  (gui-seed)
  (lt-gui-seed)
  (gui-mig-classify)
  ;; An unresolved legacy conflict is resolved here or this attempt closes.
  ;; Cancelling loses neither candidate set and writes nothing.
  (if *H566-MIG*
    (progn
      (setq rc (gui-conflict-show))
      (cond
        ( (= rc 1) (gui-mig-apply "pld") (gui-snap-save) )
        ( (= rc 2) (gui-mig-apply "lt") (gui-snap-save) )
      )
    )
  )
  ;; Cancel (or an unavailable conflict dialog) leaves the pending tuple and
  ;; ends this attempt before any main dialog, operation or store write.
  (if *H566-MIG*
    nil
    (progn
      (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
        (setq *GUI-PAGE* "station")
      )
      (princ "\nBa trang Ly trinh / Ve hinh / Tinh KL dùng chung lý trình, dóng TK, bán kính và khoảng cách X.")
      (setq rc 1)
      (while (and rc (/= rc 0))
        (setq rc (gui-show))
        (cond
          ;; Close and an accepted page change persist; opening or a refused
          ;; registration does not.
          ( (= rc 0) (gui-snap-save) )
          ( (= rc 4) (gui-snap-save) )
          ( (= rc 5)
            (setq req *GUI-REQ* *GUI-REQ* nil)
            (if (and req (listp req) (= (length req) 3))
              (cond
                ( (= (caddr req) "pick")
                  (if (gui-field-bind (cadr req)) (gui-snap-save)) )
                ;; The helper owns persistence; do not save twice.
                ( (= (caddr req) "field-clear")
                  (if (member (cadr req) (gui-text-keys))
                    (gui-clear-field (cadr req))
                    (princ "\nYêu cầu không hợp lệ. Bỏ qua.")) )
                ( (= (caddr req) "layers") (gui-lay-loop req) )
                ( (= (caddr req) "clear") (gui-clear-all) )
                ;; Save accepted inputs before an operation can throw.
                ( (= (caddr req) "op") (gui-snap-save) (gui-op (cadr req)) )
                ( (= (caddr req) "run") (gui-snap-save) (lt-gui-run) )
                ( (= (caddr req) "quad") (gui-snap-save) (lt-gui-quad-run) )
                ( T (princ "\nYêu cầu không hợp lệ. Bỏ qua.") )
              )
            )
          )
        )
      )
    )
  )
  (princ)
)

