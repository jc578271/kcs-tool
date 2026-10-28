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

(defun gui-common-keys ()
  (list "Đường tự nhiên" (tb-noi-lab) "K98" "Taluy" "Đáy đắp" "Dóng TK" "Lý trình" "Text TK")
)

;; Text TK is the independently picked label beside the centreline guide. It is
;; a single-layer field like Lý trình and does not replace the station sample.
(defun gui-text-keys ()
  (list "Lý trình" "Dóng TK" "Text TK")
)

(defun gui-multi-keys ()
  (list (tb-noi-lab) "K98" "Taluy" "Đáy đắp")
)

;; gui-seed folds the two old row names onto the canonical keys and drops unsafe
;; payloads. It never creates a display row and never arms an operation.
(defun gui-seed (/ keep old)
  (setq keep nil)
  (foreach pair *GUI-LAY*
    (if (and (listp pair) (= (type (car pair)) 'STR)
             (or (null (cdr pair)) (= (type (cdr pair)) 'STR)))
      (setq keep (cons pair keep))
    )
  )
  (setq *GUI-LAY* (reverse keep))
  (foreach old (list "Vết bùn" "Nối" "Đánh cấp" "Nối đánh cấp (nét bị cắt trước)"
                     "Nối đánh cấp (nét bị cắt - nét chính - các nét nối)")
    (if (assoc old *GUI-LAY*)
      (progn
        (gui-lay-add (tb-noi-lab) (gui-lay-get old))
        (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
      )
    )
  )
  ;; The two old K98 role lists fold onto the one K98 list, LDXKC first.
  (foreach old (list "K98 LDXKC" "K98 TC")
    (if (assoc old *GUI-LAY*)
      (progn
        (gui-lay-add "K98" (gui-lay-get old))
        (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
      )
    )
  )
  ;; The two retired role surfaces never come back into a live session.
  (foreach old (list "Lề GC" "Mặt đường")
    (if (assoc old *GUI-LAY*)
      (setq *GUI-LAY* (vl-remove (assoc old *GUI-LAY*) *GUI-LAY*))
    )
  )
)

(defun gui-row-put (lab en / old)
  (setq old (assoc lab *GUI-ROWS*))
  (setq *GUI-ROWS*
    (if old
      (subst (cons lab en) old *GUI-ROWS*)
      (append *GUI-ROWS* (list (cons lab en)))
    )
  )
  en
)

(defun gui-field-layers (lab)
  (if (= lab "KL")
    (cp-gui-names *LT-KL*)
    (tb-lay-list (gui-lay-get lab))
  )
)

;; A count is display only. The stored value stays the layer-name list.
(defun gui-lay-count (lab)
  (itoa (length (gui-field-layers lab)))
)

;; The count is the single clickable item in its value list. Rebuilding the
;; list unselected is what lets a later single click fire the f_* action again.
(defun gui-lay-count-fill (key lab)
  (start_list key)
  (add_list (gui-lay-count lab))
  (end_list)
  (set_tile key "")
)

(defun gui-dx-text (/ dx)
  (setq dx (vl-catch-all-apply 'gui-dong-dx nil))
  (if (not (numberp dx)) (setq dx *CPDG-OFF*))
  (if (numberp dx) (rtos dx 2 3) "")
)

(defun gui-lay-get (lab / pair)
  (setq pair (assoc lab *GUI-LAY*))
  (if (and pair (= (type (cdr pair)) 'STR) (/= (cdr pair) "")) (cdr pair) "")
)

(defun gui-lay-put (lab lay / old)
  (if (and (= (type lab) 'STR) (= (type lay) 'STR) (/= lay ""))
    (progn
      (setq old (assoc lab *GUI-LAY*))
      (setq *GUI-LAY*
        (if old
          (subst (cons lab lay) old *GUI-LAY*)
          (cons (cons lab lay) *GUI-LAY*)))
    )
  )
  lay
)

;; gui-lay-add appends layer names onto a row. A repeat is skipped.
(defun gui-lay-add (lab more / cur x)
  (setq cur (tb-lay-list (gui-lay-get lab)))
  (foreach x (tb-lay-list more)
    (if (not (tb-lay-share (list x) cur))
      (setq cur (append cur (list x)))
    )
  )
  (if cur (gui-lay-put lab (cp-gui-join cur)))
  cur
)

;; A field pick is one transaction. Cancellation keeps the previous accepted
;; value, and a new station/dóng pair invalidates the old calibration.
(defun gui-field-pick (lab / got lay sel ed)
  (cond
    ( (member lab (gui-text-keys))
      (setq got (vl-catch-all-apply 'cpg-pick
                  (list (strcat "\nChọn mẫu " lab ": ")
                        (cond
                          ( (= lab "Lý trình") T )
                          ( (= lab "Text TK") "tk" )
                          ( T nil )))))
      (if (or (vl-catch-all-error-p got) (null got))
        (progn (princ "\nHủy chọn. Giữ nguyên.") nil)
        (progn
          (setq lay (car got))
          (gui-lay-put lab lay)
          (gui-row-put lab (cadr got))
          ;; Each calibration owns its own invalidation: a new guide or TK
          ;; sample invalidates the TK relationship, a new station sample only
          ;; the station offset.
          (cond
            ( (= lab "Lý trình") (setq *CPDG-OFF* nil) )
            ( (= lab "Dóng TK") (setq *CPDG-OFF* nil *CPDG-TK-OFF* nil) )
            ( T (setq *CPDG-TK-OFF* nil) )
          )
          T
        )
      ) )
    ( (= lab "Bán kính")
      (initget 6)
      (setq got (vl-catch-all-apply 'getreal
                  (list "\nNhập bán kính CPDG dương. Enter giữ nguyên: ")))
      (if (or (vl-catch-all-error-p got) (not (h566-radius-p got)))
        (progn (princ "\nHủy nhập. Giữ nguyên.") nil)
        (progn (setq *CPDG-RAD* got) T)
      ) )
    ( (member lab (gui-common-keys))
      (setq sel (vl-catch-all-apply 'entsel (list (strcat "\nChọn nét cho " lab ": "))))
      (if (or (vl-catch-all-error-p sel) (null sel))
        (progn (princ "\nHủy chọn. Giữ nguyên.") nil)
        (progn
          (setq ed (h566-read (car sel) '(8)))
          (setq lay (if ed (cdr (assoc 8 ed)) nil))
          (if lay
            (if (member lab (gui-multi-keys))
              (gui-lay-add lab lay)
              (gui-lay-put lab lay)))
          (gui-row-put lab (car sel))
          T
        )
      ) )
    ( T (princ "\nDòng không hỗ trợ. Giữ nguyên.") nil )
  )
)

(defun gui-field-bind (lab)
  (if (member lab (cons "Bán kính" (gui-common-keys)))
    (gui-field-pick lab)
    (progn (princ "\nDòng không hỗ trợ. Giữ nguyên.") nil)
  )
)

;; Add is one transaction: candidates are local until Enter finishes the loop.
;; An Esc raises out of the loop, so nothing from that Add is committed.
(defun gui-lay-add-live (lab / cur sel lay done)
  (setq cur (gui-field-layers lab) done nil)
  (while (and (null done)
              (not (vl-catch-all-error-p
                     (setq sel (vl-catch-all-apply 'tb-pick
                                 (list (strcat "\nChọn một layer " lab " (Enter để xong): ")))))))
    (if (null sel)
      (setq done T)
      (progn
        (setq lay (vl-catch-all-apply 'cp-gui-lay-of (list sel)))
        (if (and (not (vl-catch-all-error-p lay)) lay (not (cp-retry-p lay))
                 (not (tb-lay-share (list lay) cur)))
          (setq cur (append cur (list lay)))
        )
      )
    )
  )
  (if done
    (progn
      (if cur
        (if (= lab "KL")
          (setq *LT-KL* cur)
          (gui-lay-put lab (cp-gui-join cur))
        )
      )
      T
    )
  )
)

;; A field clear removes that one value. The old value, its sample and the X
;; offset return if the store write fails. A multi-layer count never becomes a
;; layer name.
(defun gui-clear-field (lab / old lay rows off tko)
  (if (= lab "KL")
    (progn
      (setq old *LT-KL* *LT-KL* nil)
      (if (gui-snap-save)
        T
        (progn
          (setq *LT-KL* old)
          (princ "\nXóa trường KL thất bại: chưa ghi được cài đặt. Giữ nguyên.")
          nil
        )
      )
    )
    (progn
      (setq lay *GUI-LAY* rows *GUI-ROWS* off *CPDG-OFF* tko *CPDG-TK-OFF*)
      (setq *GUI-LAY* (vl-remove (assoc lab *GUI-LAY*) *GUI-LAY*))
      (if (member lab (gui-text-keys))
        (setq *GUI-ROWS* (vl-remove (assoc lab *GUI-ROWS*) *GUI-ROWS*))
      )
      ;; Lý trình owns the station offset; Text TK owns the TK offset; the
      ;; shared guide invalidates both.
      (cond
        ( (= lab "Lý trình") (setq *CPDG-OFF* nil) )
        ( (= lab "Dóng TK") (setq *CPDG-OFF* nil *CPDG-TK-OFF* nil) )
        ( (= lab "Text TK") (setq *CPDG-TK-OFF* nil) )
      )
      (if (gui-snap-save)
        T
        (progn
          (setq *GUI-LAY* lay *GUI-ROWS* rows
                *CPDG-OFF* off *CPDG-TK-OFF* tko)
          (princ "\nXóa trường thất bại: chưa ghi được cài đặt. Giữ nguyên.")
          nil
        )
      )
    )
  )
)

;; gui-dong-dx is the picked dóng X minus the picked station-text X.
;; nil until both rows are registered.
(defun gui-dong-dx (/ den ten sg pts sdx stx)
  (setq den (gui-src "Dóng TK"))
  (setq ten (gui-src "Lý trình"))
  (setq sg (if den (tb-segs den) nil))
  (setq pts (if sg (kg-chain sg) nil))
  (setq sdx (if (and pts (cdr pts)) (kg-chain-x pts) nil))
  (setq stx (if ten (kg-text-x ten) nil))
  (if (and (numberp sdx) (numberp stx)) (- sdx stx) nil)
)

;; gui-tk-dx is the picked dóng X minus the picked Text TK alignment X. It is a
;; second, independent calibration: Text TK is not a lý trình label.
(defun gui-tk-dx (/ den ken)
  (setq den (gui-src "Dóng TK") ken (gui-src "Text TK"))
  (if (and den ken) (cpg-tk-offset ken den) nil)
)

(defun gui-tk-dx-text (/ dx)
  (setq dx (vl-catch-all-apply 'gui-tk-dx nil))
  (if (not (numberp dx)) (setq dx *CPDG-TK-OFF*))
  (if (numberp dx) (rtos dx 2 3) "")
)

(defun gui-stat (row / lab)
  (setq lab (car row))
  (cond
    ( (= lab "Khoảng cách X") (gui-dx-text) )
    ( (= lab "Bán kính") (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) "") )
    ( (= lab "KL") (gui-lay-count "KL") )
    ( (member lab (gui-multi-keys)) (gui-lay-count lab) )
    ( T (gui-lay-get lab) )
  )
)

(defun gui-stat-demo (/ old)
  (setq old *GUI-LAY* *GUI-LAY* nil)
  (gui-lay-put (tb-noi-lab) "BUN")
  (gui-lay-put "K98" "CAP")
  (if (or (/= (gui-stat (cons (tb-noi-lab) nil)) "1")
          (/= (gui-stat (cons "K98" nil)) "1")
          (/= (tb-lay nil (tb-noi-lab)) "BUN")
          (/= (tb-lay nil "K98") "CAP"))
    (princ "\ngui-stat-demo failed")
  )
  (gui-lay-put "K98" "CAP,CAP2")
  (if (/= (gui-stat (cons "K98" nil)) "2")
    (princ "\ngui-stat-demo failed")
  )
  (setq *GUI-LAY* old)
)

(if (vl-catch-all-error-p (vl-catch-all-apply 'gui-stat-demo nil))
  (princ "\ngui-stat-demo failed")
)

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

(defun gui-actions ()
  (gui-tabs)
  (action_tile "f_noinet" "(gui-request \"pld\" \"Nối nét thấp\" \"layers\")")
  (action_tile "f_k98" "(gui-request \"pld\" \"K98\" \"layers\")")
  (action_tile "f_taluy" "(gui-request \"pld\" \"Taluy\" \"layers\")")
  (action_tile "f_daydap" "(gui-request \"pld\" \"Đáy đắp\" \"layers\")")
  (action_tile "op_bienk98" "(gui-request \"pld\" \"bienk98\" \"op\")")
  (action_tile "op_danhcap" "(gui-request \"pld\" \"danhcap\" \"op\")")
  (action_tile "op_bok98" "(gui-request \"pld\" \"bok98\" \"op\")")
  (action_tile "op_bolopdap" "(gui-request \"pld\" \"bolopdap\" \"op\")")
  (action_tile "op_cpdg" "(gui-request \"pld\" \"cpdg\" \"op\")")
  (action_tile "op_dongtk" "(gui-request \"pld\" \"dongtk\" \"op\")")
)

(defun station-gui-actions ()
  (gui-tabs)
  (action_tile "f_lytrinh" "(gui-request \"station\" \"Lý trình\" \"pick\")")
  (action_tile "c_lytrinh" "(gui-request \"station\" \"Lý trình\" \"field-clear\")")
  (action_tile "f_dong" "(gui-request \"station\" \"Dóng TK\" \"pick\")")
  (action_tile "c_dong" "(gui-request \"station\" \"Dóng TK\" \"field-clear\")")
  (action_tile "f_texttk" "(gui-request \"station\" \"Text TK\" \"pick\")")
  (action_tile "c_texttk" "(gui-request \"station\" \"Text TK\" \"field-clear\")")
  (action_tile "f_rad" "(gui-request \"station\" \"Bán kính\" \"pick\")")
  (action_tile "op_dangky" "(gui-request \"station\" \"giuak98\" \"op\")")
)

(defun lt-gui-actions ()
  (gui-tabs)
  (action_tile "f_kl" "(gui-request \"kl\" \"KL\" \"layers\")")
  (action_tile "run" "(gui-request \"kl\" \"\" \"run\")")
  (action_tile "op_quad_coords" "(gui-request \"kl\" \"\" \"quad\")")
)

(defun gui-fill ()
  (gui-lay-count-fill "f_noinet" (tb-noi-lab))
  (gui-lay-count-fill "f_k98" "K98")
  (gui-lay-count-fill "f_taluy" "Taluy")
  (gui-lay-count-fill "f_daydap" "Đáy đắp")
)

(defun station-gui-fill ()
  (set_tile "v_lytrinh" (gui-lay-get "Lý trình"))
  (set_tile "v_dong" (gui-lay-get "Dóng TK"))
  (set_tile "v_texttk" (gui-lay-get "Text TK"))
  (set_tile "v_rad" (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) ""))
  (set_tile "v_dx" (gui-dx-text))
  (set_tile "v_dx_tk" (gui-tk-dx-text))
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

(defun gui-picked (lab / en)
  (setq en (gui-src lab))
  (if en (list en (list 0 0 0)) nil)
)

;; Source geometry must belong to the captured visible selection. There is no
;; database/window fallback for hidden TK guides; LAYON before registration.
(defun gui-zone-has (en)
  (or (not *GUI-FROM*)
      (and *GUI-ZONE* (= (type en) 'ENAME) (ssmemb en *GUI-ZONE*)))
)

(defun gui-mid (a b)
  (list (/ (+ (car a) (car b)) 2.0) (/ (+ (cadr a) (cadr b)) 2.0) 0.0)
)

;; gui-capture is the one authoritative zone selection. A native Crossing
;; selection only sees geometry visible in the drawing area, so a large window
;; can silently miss every section that is off screen. Bring the window into
;; view, capture the same UCS crossing, then restore the opening view. Zooming
;; moves the view only: the zone is still exactly the crossing result for
;; these corners, never a widened drawing-wide scan. A capture without a
;; confirmed zoom is refused. Guard native view/selection calls, restore the
;; saved view even after an unconfirmed zoom, and restore object snap mode.
;; Zoom Previous is a fallback only after a confirmed zoom, never a failed one.
;; flt is the caller's ssget filter, or nil for every entity in the window.
(defun gui-capture (p1 p2 flt / w1 w2 box osmd snap zok back zone perf)
  (setq perf (h566-perf "bat-dau-quet-vung" nil))
  (setq osmd (getvar "OSMODE"))
  (setq w1 (trans p1 1 0) w2 (trans p2 1 0))
  (setq box (list (min (car w1) (car w2)) (min (cadr w1) (cadr w2))
                  (max (car w1) (car w2)) (max (cadr w1) (cadr w2))))
  (setq snap (vl-catch-all-apply 'cp-view-get nil))
  (setq zok (vl-catch-all-apply 'cp-zoom-box (list box)))
  (setq perf (h566-perf "ZOOM-Window" perf))
  (if (and (not (vl-catch-all-error-p zok)) zok)
    (setq zone (vl-catch-all-apply 'ssget (list "C" p1 p2 flt)))
  )
  (setq perf (h566-perf "quet-vung-Crossing" perf))
  (if (and snap (not (vl-catch-all-error-p snap)))
    (setq back (vl-catch-all-apply 'cp-view-put (list snap)))
  )
  (if (and (not (vl-catch-all-error-p zok)) zok
           (or (vl-catch-all-error-p back) (null back)))
    (setq back (vl-catch-all-apply 'cp-zoom-back nil))
  )
  (if (and (numberp osmd) (/= (getvar "OSMODE") osmd))
    (setvar "OSMODE" osmd)
  )
  (h566-perf "ZOOM-tra-view" perf)
  (if (or (vl-catch-all-error-p zone)
          (vl-catch-all-error-p back) (null back)) nil zone)
)

;; cp-window-ssget is the one point-window selection the commands may use. A
;; native Crossing only returns geometry the drawing area shows, so a window
;; larger than the view silently loses its off-screen part. Inside a GUI
;; operation the captured zone is already view-independent: re-apply the same
;; type/layer filter to it and select nothing again. Outside it, fit the same
;; box into view, select, then restore. typs and lays are exact names; nil for
;; either means every entity.
(defun cp-window-ssget (p1 p2 typs lays / out i en ed wt want tf a)
  (if *GUI-FROM*
    (progn
      (setq out (ssadd) i 0 wt (mapcar 'strcase typs) want (mapcar 'strcase lays))
      (if *GUI-ZONE*
        (while (< i (sslength *GUI-ZONE*))
          (setq en (ssname *GUI-ZONE* i) ed (h566-read en '(0 8)))
          (if (and ed
                   (or (null typs) (member (strcase (cdr (assoc 0 ed))) wt))
                   (or (null lays) (member (strcase (cdr (assoc 8 ed))) want)))
            (ssadd en out))
          (setq i (1+ i))
        )
      )
      ;; An empty set is truthy in AutoLISP; callers must see nil.
      (if (> (sslength out) 0) out)
    )
    (progn
      (foreach a typs (setq tf (if tf (strcat tf "," a) a)))
      (gui-capture p1 p2
        (append (if tf (list (cons 0 tf)) nil)
                (if lays (list (cons 8 (bc-lay-str lays))) nil))
      )
    )
  )
)

;; One button, one operation. The window is complete before the flags are set,
;; so a cancelled pick cannot start a command on a half-built window. Only the
;; window prompts are guarded; the native command owns its own *error* cleanup,
;; so a native failure propagates instead of being claimed as success here.
(defun gui-op (key / p1 p2 zone *GUI-ZONE*)
  (if (not (member key (list "giuak98" "bienk98" "danhcap" "cpdg" "dongtk"
                             "bok98" "bolopdap")))
    (princ "\nThao tác không hợp lệ. Không chạy lệnh.")
    (progn
      (setq p1 (vl-catch-all-apply 'getpoint
                  (list "\nGóc thứ nhất của vùng quét: ")))
      (if (or (vl-catch-all-error-p p1) (null p1))
        (princ "\nChưa chọn vùng. Không kẻ.")
        (progn
          (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
          (if (or (vl-catch-all-error-p p2) (null p2))
            (princ "\nChưa chọn góc thứ hai. Không kẻ.")
            (progn
              ;; Capture the native crossing selection once, with the window in
              ;; view. This exact set, not a later global ssget, is the
              ;; authoritative source scope.
              (setq zone (gui-capture p1 p2 nil))
              (if (or (vl-catch-all-error-p zone) (null zone)
                      (= 0 (sslength zone)))
                (princ "\nVùng chọn rỗng hoặc không đưa được vào màn hình. Không kẻ.")
                (progn
                  (setq *GUI-FROM* T)
                  (setq *GUI-WIN* (list p1 p2))
                  (setq *GUI-ZONE* zone)
                  (cond
                    ( (= key "giuak98") (h566-op-giuak98) )
                    ( (= key "bienk98") (h566-op-bienk98) )
                    ( (= key "danhcap") (h566-op-danhcap) )
                    ( (= key "dongtk") (h566-op-dongtk) )
                    ( (= key "bok98") (h566-op-bok98) )
                    ( (= key "bolopdap") (h566-op-bolopdap) )
                    ( T (h566-op-cpdg) )
                  )
                  (setq *GUI-ZONE* nil)
                  (setq *GUI-FROM* nil)
                  (setq *GUI-WIN* nil)
                )
              )
            )
          )
        )
      )
    )
  )
  (princ)
)

;; The layer subdialog reads one whitelisted field. Add, remove and field-clear
;; close it first; the caller then acts and reopens it on the same page. Remove
;; captures the selected raw index before the dialog closes.
(defun gui-lay-show (field / path id rc dlg x sel)
  (setq path (gui-path))
  (if (null path)
    (progn
      (princ "\nKhông thấy hoang_566.dcl. H566 dừng.")
      (list 0 nil)
    )
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        (progn
          (princ "\nKhông mở được hộp thoại. H566 dừng.")
          (list 0 nil)
        )
        (progn
          (if (not (new_dialog "layers_gui" id))
            (progn
              (unload_dialog id)
              (princ "\nKhông mở được hộp thoại. H566 dừng.")
              (list 0 nil)
            )
            (progn
              (set_tile "lay_title" (strcat "Layer: " field))
              (start_list "layers" 3)
              (foreach x (gui-field-layers field)
                (add_list x)
              )
              (end_list)
              (set_tile "layers" "")
              (action_tile "remove"
                "(progn (setq sel (get_tile \"layers\")) (done_dialog 3))")
              (action_tile "add" "(done_dialog 1)")
              (action_tile "clear" "(done_dialog 2)")
              (action_tile "close" "(done_dialog 0)")
              (setq rc (start_dialog))
              (unload_dialog id)
              (list rc sel)
            )
          )
        )
      )
    )
  )
)

(defun gui-lay-loop (req / field rc res sel names n keep i x old)
  (setq field (cadr req))
  (if (not (or (= field "KL") (member field (gui-multi-keys))))
    (princ "\nDòng layer không hợp lệ.")
    (progn
      (setq rc 1)
      (while (and rc (/= rc 0))
        (setq res (gui-lay-show field) rc (car res) sel (cadr res))
        (cond
          ( (= rc 1) (if (gui-lay-add-live field) (gui-snap-save)) )
          ( (= rc 2) (gui-clear-field field) )
          ( (= rc 3)
            (setq names (gui-field-layers field))
            (setq n (if (= (type sel) 'STR) (atoi sel) -1))
            (if (and (= (type sel) 'STR) (/= sel "") (= (itoa n) sel)
                     (>= n 0) (< n (length names)))
              (progn
                (setq keep nil i 0)
                (foreach x names
                  (if (/= i n) (setq keep (append keep (list x))))
                  (setq i (1+ i))
                )
                (if keep
                  (progn
                    (setq old (if (= field "KL") *LT-KL* (gui-lay-get field)))
                    (if (= field "KL")
                      (setq *LT-KL* keep)
                      (gui-lay-put field (cp-gui-join keep))
                    )
                    (if (not (gui-snap-save))
                      (progn
                        (if (= field "KL")
                          (setq *LT-KL* old)
                          (gui-lay-put field old)
                        )
                        (princ "\nXóa layer thất bại: chưa ghi được cài đặt. Giữ nguyên.")
                      )
                    )
                  )
                  (gui-clear-field field)
                )
              )
            )
          )
        )
      )
    )
  )
  (if (member (car req) (list "station" "pld" "kl"))
    (setq *GUI-PAGE* (car req))
  )
)

;; Main Clear all is an input operation: no command, entity or file edge.
(defun gui-clear-all (/ old page)
  (setq old (list *GUI-LAY* *GUI-ROWS* *CPDG-RAD* *CPDG-OFF* *LT-KL*
                  *LT-TEXT* *LT-DONG* *LT-RAD* *LT-TEXT-SAMPLE* *LT-DONG-SAMPLE*
                  *GUI-PICK* *GUI-REQ* *GUI-FROM* *GUI-WIN* *GUI-TICK* *LT-PICK*
                  *H566-MIG* *H566-GUI-VER* *CPDG-TK-OFF*))
  (setq page *GUI-PAGE*)
  (setq *GUI-LAY* nil *GUI-ROWS* nil *CPDG-RAD* nil *CPDG-OFF* nil *CPDG-TK-OFF* nil
        *LT-KL* nil *LT-TEXT* nil *LT-DONG* nil *LT-RAD* nil
        *LT-TEXT-SAMPLE* nil *LT-DONG-SAMPLE* nil
        *GUI-PICK* nil *GUI-REQ* nil *GUI-FROM* nil *GUI-WIN* nil
        *GUI-TICK* nil *LT-PICK* nil *H566-MIG* nil *H566-GUI-VER* 1)
  (if (not (member page (list "station" "pld" "kl")))
    (setq page "station")
  )
  (setq *GUI-PAGE* page)
  (if (gui-snap-save)
    T
    (progn
      (setq *GUI-LAY* (nth 0 old) *GUI-ROWS* (nth 1 old)
            *CPDG-RAD* (nth 2 old) *CPDG-OFF* (nth 3 old)
            *LT-KL* (nth 4 old) *LT-TEXT* (nth 5 old)
            *LT-DONG* (nth 6 old) *LT-RAD* (nth 7 old)
            *LT-TEXT-SAMPLE* (nth 8 old) *LT-DONG-SAMPLE* (nth 9 old)
            *GUI-PICK* (nth 10 old) *GUI-REQ* (nth 11 old)
            *GUI-FROM* (nth 12 old) *GUI-WIN* (nth 13 old)
            *GUI-TICK* (nth 14 old) *LT-PICK* (nth 15 old)
            *H566-MIG* (nth 16 old) *H566-GUI-VER* (nth 17 old)
            *CPDG-TK-OFF* (nth 18 old))
      (princ "\nXóa tất cả thất bại: chưa ghi được cài đặt. Đã giữ nguyên giá trị.")
      nil
    )
  )
)

(defun cp-gui-names (lst / ok s)
  (if (listp lst)
    (progn
      (setq ok T)
      (foreach s lst
        (if (not (and (= (type s) 'STR) (/= s "")))
          (setq ok nil)
        )
      )
      (if ok lst nil)
    )
  )
)

;; cp-gui-join is the comma format for the layer lists shown on the dialog.
(defun cp-gui-join (lst / out s)
  (setq out "")
  (foreach s lst
    (setq out (if (= out "") s (strcat out "," s)))
  )
  out
)

;; ---------------------------------------------------------------------------
;; GUI settings persist as one data-only env string, H566_GUI_SETTINGS_V1.
;; Loading reads the text, never evaluates it, and accepts only named keys with
;; their allowed shapes. APPLOAD loads once; a dialog return or an accepted
;; registration saves. A missing or rejected snapshot leaves the session as is.
;; ---------------------------------------------------------------------------

;; gui-snap-lay normalizes one comma layer string, or nil when it is not safe.
(defun gui-snap-lay (raw / names)
  (setq names (if (= (type raw) 'STR) (cp-gui-names (tb-lay-list raw)) nil))
  (if names (cp-gui-join names))
)

;; gui-snap-lt-ok accepts nil, or one or many non-empty layer names.
(defun gui-snap-lt-ok (val one / names)
  (cond
    ( (null val) T )
    ( T
      (setq names (cp-gui-names val))
      (if names (if one (= (length names) 1) T))
    )
  )
)

;; gui-mig-classify normalizes the one old store without prompting. It sets the
;; session-ready marker; a conflict keeps both complete candidate sets in
;; *H566-MIG* until the user chooses in the product.
(defun gui-mig-classify (/ t1 d1 r1 t2 d2 r2 same)
  (if (null *H566-GUI-VER*)
    (progn
      (setq t1 (tb-lay-list (gui-lay-get "Lý trình")))
      (setq d1 (tb-lay-list (gui-lay-get "Dóng TK")))
      (setq t2 (cp-gui-names *LT-TEXT*))
      (setq d2 (cp-gui-names *LT-DONG*))
      (setq r1 (if (h566-radius-p *CPDG-RAD*) *CPDG-RAD* nil))
      (setq r2 (if (h566-radius-p *LT-RAD*) *LT-RAD* nil))
      (if (/= (length t1) 1) (setq t1 nil))
      (if (/= (length d1) 1) (setq d1 nil))
      (if (/= (length t2) 1) (setq t2 nil))
      (if (/= (length d2) 1) (setq d2 nil))
      (setq same
        (and
          (or (null t1) (null t2) (= (strcase (car t1)) (strcase (car t2))))
          (or (null d1) (null d2) (= (strcase (car d1)) (strcase (car d2))))
          (or (null r1) (null r2) (equal r1 r2))))
      (if same
        (progn
          (if (null t1) (setq t1 t2))
          (if (null d1) (setq d1 d2))
          (if (null r1) (setq r1 r2))
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if t1 (gui-lay-put "Lý trình" (car t1)))
          (if d1 (gui-lay-put "Dóng TK" (car d1)))
          (setq *CPDG-RAD* r1)
          (setq *LT-TEXT* t1 *LT-DONG* d1 *LT-RAD* r1)
          (setq *H566-MIG* nil))
        (setq *H566-MIG* (list t1 d1 r1 t2 d2 r2))
      )
      (setq *H566-GUI-VER* 1))
  )
)

(defun gui-mig-text (i / m)
  (setq m *H566-MIG*)
  (if m
    (strcat "Ly trinh: " (if (nth i m) (car (nth i m)) "(trong)")
            " / Dong TK: "
            (if (nth (1+ i) m) (car (nth (1+ i) m)) "(trong)")
            " / Ban kinh: "
            (if (nth (+ i 2) m) (rtos (nth (+ i 2) m) 2 3) "(trong)"))
  )
)

;; Apply the explicit choice; the store is written by the caller on success.
(defun gui-mig-apply (side / m)
  (setq m *H566-MIG*)
  (if m
    (progn
      (if (= side "pld")
        (progn
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if (nth 0 m) (gui-lay-put "Lý trình" (car (nth 0 m))))
          (if (nth 1 m) (gui-lay-put "Dóng TK" (car (nth 1 m))))
          (setq *CPDG-RAD* (nth 2 m)))
        (progn
          (setq *GUI-LAY* (vl-remove (assoc "Lý trình" *GUI-LAY*) *GUI-LAY*))
          (setq *GUI-LAY* (vl-remove (assoc "Dóng TK" *GUI-LAY*) *GUI-LAY*))
          (if (nth 3 m) (gui-lay-put "Lý trình" (car (nth 3 m))))
          (if (nth 4 m) (gui-lay-put "Dóng TK" (car (nth 4 m))))
          (setq *CPDG-RAD* (nth 5 m))
          ;; A remembered offset belongs only to the pair it was measured on.
          (if (or (not (equal (nth 3 m) (nth 0 m)))
                  (not (equal (nth 4 m) (nth 1 m))))
            (setq *CPDG-OFF* nil))))
      ;; A legacy station set cannot invent a TK calibration, and its rows were
      ;; measured on a guide that may just have been superseded.
      (setq *GUI-ROWS* (vl-remove (assoc "Text TK" *GUI-ROWS*) *GUI-ROWS*))
      (setq *CPDG-TK-OFF* nil)
      (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
      (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
      (setq *LT-RAD* *CPDG-RAD*)
      (setq *H566-MIG* nil)
      (setq *H566-GUI-VER* 1)
      T)
  )
)

(defun gui-conflict-show (/ path id rc)
  (setq path (gui-path))
  (if (null path)
    0
    (progn
      (setq id (load_dialog path))
      (if (or (null id) (not (numberp id)) (< id 1))
        0
        (progn
          (if (not (new_dialog "common_conflict" id))
            (progn (unload_dialog id) 0)
            (progn
              (set_tile "c_pld" (strcat "PLD: " (gui-mig-text 0)))
              (set_tile "c_lt" (strcat "Ly trinh cu: " (gui-mig-text 3)))
              (action_tile "use_pld" "(done_dialog 1)")
              (action_tile "use_lt" "(done_dialog 2)")
              (action_tile "cancel" "(done_dialog 0)")
              (setq rc (start_dialog))
              (unload_dialog id)
              rc))))
    )
  )
)

;; gui-snap-save writes one canonical snapshot with explicit nil for cleared
;; fields. T only follows a successful native store write.
(defun gui-snap-save (/ out key val res)
  (gui-mig-classify)
  (if *H566-MIG*
    (progn
      (princ "\nCó lựa chọn lý trình cũ chưa giải quyết. Chưa ghi đè H566_GUI_SETTINGS_V1.")
      nil
    )
    (progn
      (setq out (list (list "h566-ver" 1)))
      (foreach key (gui-common-keys)
        (setq val (gui-snap-lay (gui-lay-get key)))
        (setq out (append out (list (list key (if val val nil)))))
      )
      (setq out (append out (list (list "cpg-rad"
        (if (h566-radius-p *CPDG-RAD*) *CPDG-RAD* nil)))))
      ;; The X calibration is a scalar, never an ENAME. A live measurement
      ;; seeds the in-session memory when no value is recorded yet, so a later
      ;; hidden or off source still shows and stores the last accepted pair.
      ;; Only an explicit pick or clear replaces that memory, with nil.
      (setq val (vl-catch-all-apply 'gui-dong-dx nil))
      (if (numberp val)
        (if (null *CPDG-OFF*) (setq *CPDG-OFF* val))
        (setq val *CPDG-OFF*))
      (setq out (append out (list (list "cpg-off" (if (numberp val) val nil)))))
      (setq val (vl-catch-all-apply 'gui-tk-dx nil))
      (if (numberp val)
        (if (null *CPDG-TK-OFF*) (setq *CPDG-TK-OFF* val))
        (setq val *CPDG-TK-OFF*))
      (setq out (append out (list (list "cpg-tk-off" (if (numberp val) val nil)))))
      (setq out (append out (list (list "lt-kl"
        (if (gui-snap-lt-ok *LT-KL* nil) *LT-KL* nil)))))
      (setq out (append out (list (list "page" *GUI-PAGE*))))
      (setq res (vl-catch-all-apply 'setenv
                  (list "H566_GUI_SETTINGS_V1" (vl-prin1-to-string out))))
      (if (or (vl-catch-all-error-p res) (null res))
        (progn
          (princ "\nKhông lưu được cài đặt GUI vào H566_GUI_SETTINGS_V1.")
          nil)
        T)
    )
  )
)

;; gui-snap-ok accepts only the named keys with their allowed shapes. nil is the
;; canonical cleared value; a present invalid value rejects the whole snapshot.
(defun gui-snap-ok (res / e key val ok seen)
  (setq ok (and (listp res) res) seen nil)
  (foreach e (if ok res nil)
    (if ok
      (if (or (not (listp e)) (null e) (not (listp (cdr e)))
              (/= (length e) 2)
              (not (= (type (car e)) 'STR)) (member (car e) seen))
        (setq ok nil)
        (progn
          (setq key (car e) val (cadr e))
          (setq seen (cons key seen))
          (cond
            ( (= key "h566-ver")
              (if (not (equal val 1)) (setq ok nil)) )
            ( (member key (gui-text-keys))
              (if (and (not (null val))
                       (not (and (= (type val) 'STR)
                                 (= (length (tb-lay-list val)) 1))))
                (setq ok nil)) )
            ( (member key (gui-common-keys))
              (if (and (not (null val)) (not (gui-snap-lay val)))
                (setq ok nil)) )
            ;; Retired role surfaces: reject a malformed legacy value, but a
            ;; well-formed one is accepted and then discarded on load.
            ( (member key (list "Lề GC" "Mặt đường"))
              (if (and (not (null val)) (not (gui-snap-lay val)))
                (setq ok nil)) )
            ( (member key (list "giuak98" "bienk98" "danhcap" "cpdg"))
              (if (not (member val (list "0" "1"))) (setq ok nil)) )
            ( (member key (list "cpg-rad" "lt-rad"))
              (if (and (not (null val))
                       (not (h566-radius-p val)))
                (setq ok nil)) )
            ( (member key (list "cpg-off" "cpg-tk-off"))
              (if (and (not (null val)) (not (numberp val))) (setq ok nil)) )
            ( (member key (list "lt-text" "lt-dong"))
              (if (not (gui-snap-lt-ok val T)) (setq ok nil)) )
            ( (= key "lt-kl")
              (if (not (gui-snap-lt-ok val nil)) (setq ok nil)) )
            ( (= key "page")
              (if (not (or (null val)
                           (member val (list "station" "pld" "kl" "lt"))))
                (setq ok nil)) )
            ( T (setq ok nil) )
          )
        )
      )
    )
  )
  ok
)

;; gui-snap-load reads the stored text as data and replaces only safe globals.
;; A canonical snapshot assigns every owned field, including nil. A legacy one
;; is classified without prompting; a conflict waits for an explicit choice.
(defun gui-snap-load (/ raw res ok e key val lay ver)
  (setq raw (vl-catch-all-apply 'getenv (list "H566_GUI_SETTINGS_V1")))
  (if (and (not (vl-catch-all-error-p raw)) (= (type raw) 'STR) (/= raw ""))
    (progn
      (setq res (vl-catch-all-apply 'read (list raw)))
      (setq ok (if (vl-catch-all-error-p res)
                 nil
                 (vl-catch-all-apply 'gui-snap-ok (list res))))
      (if (and (not (vl-catch-all-error-p ok)) ok)
        (progn
          (setq lay nil ver nil)
          (foreach e res
            (setq key (car e) val (cadr e))
            (cond
              ( (= key "h566-ver") (setq ver val) )
              ( (member key (gui-common-keys))
                (setq lay (append lay (list (cons key (gui-snap-lay val))))) )
              ( (= key "cpg-rad") (setq *CPDG-RAD* val) )
              ( (= key "cpg-off") (setq *CPDG-OFF* val) )
              ( (= key "cpg-tk-off") (setq *CPDG-TK-OFF* val) )
              ( (= key "lt-rad") (setq *LT-RAD* val) )
              ( (= key "lt-text") (setq *LT-TEXT* val) )
              ( (= key "lt-dong") (setq *LT-DONG* val) )
              ( (= key "lt-kl") (setq *LT-KL* val) )
              ( (= key "page") (setq *GUI-PAGE* val) )
            )
          )
          (setq *GUI-LAY* lay)
          (setq *GUI-ROWS* nil)
          (setq *GUI-PICK* nil *GUI-TICK* nil *LT-PICK* nil)
          (if (= ver 1)
            (progn
              ;; A valid older snapshot owns the new fields too: absent Text TK
              ;; and cpg-tk-off are cleared, never inherited from this session.
              (if (not (assoc "cpg-tk-off" res)) (setq *CPDG-TK-OFF* nil))
              (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
              (if (/= (length *LT-TEXT*) 1) (setq *LT-TEXT* nil))
              (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
              (if (/= (length *LT-DONG*) 1) (setq *LT-DONG* nil))
              (setq *LT-RAD* *CPDG-RAD*)
              (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
                (setq *GUI-PAGE* "station"))
              (setq *H566-MIG* nil)
              (setq *H566-GUI-VER* 1))
            (progn
              (if (= *GUI-PAGE* "lt") (setq *GUI-PAGE* "kl"))
              (if (not (member *GUI-PAGE* (list "station" "pld" "kl")))
                (setq *GUI-PAGE* "station"))
              (gui-mig-classify))
          )
        )
      )
    )
  )
)

;; gui-snap-once loads one snapshot per session. A later APPLOAD sees the
;; marker and keeps the values the user changed in this session.
(defun gui-snap-once ()
  (if (null *H566-GUI-LOADED*)
    (progn
      (gui-snap-load)
      (setq *H566-GUI-LOADED* T)
    )
  )
)

;; cp-role-pts keeps the box centers of one source layer, in record order.
(defun cp-role-pts (records lay / out it pt)
  (setq out nil)
  (foreach it records
    (if (and lay (= (strcase (car it)) (strcase lay))
             (setq pt (cp-u-pt it)))
      (setq out (cons pt out))
    )
  )
  (reverse out)
)

;; cp-gui-lay-of accepts or refuses one existing selection and returns its layer.
(defun cp-gui-lay-of (sel / ed lay)
  (if sel
    (progn
      (setq ed (h566-read (car sel) '(0 8)))
      (setq lay (if ed (cdr (assoc 8 ed)) nil))
      (cond
        ( (and ed (= (cdr (assoc 0 ed)) "INSERT"))
          (alert "Đối tượng chọn là BLOCK. Lệnh không phá khối. CPDG dừng.") nil )
        ( (or (null lay) (= lay ""))
          (princ "\nĐối tượng không có layer. Không đăng ký.") nil )
        ;; A marker on the H566 output layer is refused by role, and says so.
        ;; Reporting it as a hidden source sent the operator to LAYON/THAW for nothing.
        ( (cp-output-layer-p lay)
          (princ "\nDa chon layer H566_vongtron (vong tron dang ky), khong phai mau nguon. Chon lai TEXT/MTEXT ly trinh hoac dong TK.") "*CPDG-RETRY*" )
        ( (not (cp-source-visible-p (car sel)))
          (princ (strcat "\nNguon dang an (layer: " lay "). Hay LAYON/THAW truoc khi chon mau.")) nil )
        ( (cp-lay-bad lay)
          (alert (strcat "Layer " lay " đang đóng băng hoặc đang khóa. CPDG dừng.")) nil )
        ( T lay )
      )
    )
  )
)

;; cp-gui-pick-layer reads one sample and returns its layer, or nil after refusing it.
;; A marker tap re-asks in place instead of cancelling the whole pick.
(defun cp-gui-pick-layer (msg / sel lay)
  (setq sel (entsel msg) lay (cp-gui-lay-of sel))
  (while (cp-retry-p lay)
    (setq sel (entsel msg) lay (cp-gui-lay-of sel)))
  lay
)

;; Use the same finite, open, straight-chain reference X as PLD.
(defun cpg-dong-x (ent / segs pts ends)
  (if (and (= (type ent) 'ENAME) (cp-source-visible-p ent) (not (tb-closed-p ent))
           (setq segs (tb-segs ent)) (setq pts (kg-chain segs)) (cdr pts))
    (progn
      (setq ends (kg-low-end pts))
      (if (> (distance (car ends) (cadr ends)) 1e-8) (kg-chain-x pts))
    )
  )
)

(defun cpg-offset (tent dent / tx dx)
  (if (and (cp-source-visible-p tent) (cp-source-visible-p dent))
    (setq tx (vl-catch-all-apply 'kg-text-x (list tent))
          dx (vl-catch-all-apply 'cpg-dong-x (list dent))))
  (if (and (not (vl-catch-all-error-p tx)) (numberp tx)
           (not (vl-catch-all-error-p dx)) (numberp dx))
    (- dx tx)
  )
)

;; cpg-tk-offset is the same signed measurement on the Text TK pair. The TK
;; label may hold any text; only its alignment X is used.
(defun cpg-tk-offset (tent dent)
  (cpg-offset tent dent)
)

;; cpg-tk-off is the independent TK calibration. A live sample pair is exact;
;; otherwise the remembered scalar is reused. The scalar is only trusted when
;; the per-section resolver finds local geometry that confirms it.
(defun cpg-tk-off (/ den ken off)
  (setq den (gui-src "Dóng TK") ken (gui-src "Text TK"))
  (if (and den ken) (setq off (cpg-tk-offset ken den)))
  (if (numberp off) off *CPDG-TK-OFF*)
)

;; cpg-off is the one signed X calibration for the scan commands. A live sample
;; pair is exact. Otherwise the remembered value is reused only when a current
;; text on the Lý trình layer and a current dóng on the Dóng TK layer still sit
;; exactly that far apart. Without a current match there is no calibration.
(defun cpg-off (/ tent dent off tlays dlays tl txs dxs tx dx it ok)
  (setq tent (gui-src "Lý trình") dent (gui-src "Dóng TK"))
  (if (and tent dent) (setq off (cpg-offset tent dent)))
  (if (numberp off)
    off
    (progn
      (setq tlays (cp-st-visible-lays (tb-lay-list (gui-lay-get "Lý trình"))))
      (setq dlays (cp-st-visible-lays (tb-lay-list (gui-lay-get "Dóng TK"))))
      (if (and (numberp *CPDG-OFF*) tlays dlays)
        (progn
          (foreach tl tlays
            (setq txs (append txs (kg-text-xs tl nil nil)))
          )
          (foreach it (bc-records dlays)
            (setq dx (vl-catch-all-apply 'cpg-dong-x (list (car it))))
            (if (and (not (vl-catch-all-error-p dx)) (numberp dx))
              (setq dxs (cons dx dxs))
            )
          )
          ;; Sorted walks avoid checking every text against every dong.
          (setq txs (vl-sort txs '<) dxs (vl-sort dxs '<))
          (while (and txs dxs (not ok))
            (setq tx (- (car dxs) (car txs) *CPDG-OFF*))
            (cond
              ( (<= (abs tx) 1e-6) (setq ok T) )
              ( (< tx 0.0) (setq dxs (cdr dxs)) )
              ( T (setq txs (cdr txs)) )
            )
          )
          (if ok *CPDG-OFF*)
        )
      )
    )
  )
)

;; Keep the sample entity, not just its layer, so the offset can be measured.
;; textp T is a lý trình label, "tk" is a Text TK label (no station parse), and
;; nil is a finite guide. The two arguments are unchanged for every CPDGX caller.
(defun cpg-pick (msg textp / sel lay en x)
  (setq sel (tb-pick msg) lay (cp-gui-lay-of sel))
  ;; A marker tap re-asks in place; only Enter or a real refusal ends the pick.
  (while (cp-retry-p lay)
    (setq sel (tb-pick msg) lay (cp-gui-lay-of sel)))
  (if lay
    (progn
      (setq en (car sel))
      (setq x (vl-catch-all-apply (if textp 'kg-text-x 'cpg-dong-x) (list en)))
      (cond
        ( (or (vl-catch-all-error-p x) (not (numberp x)))
          (princ (if textp "\nChọn chữ TEXT/MTEXT có điểm căn."
                          "\nChọn dóng TK mở gồm các đoạn thẳng, như PLD.")) nil )
        ( (and (= textp T) (null (cpg-station-m (cdr (assoc 1 (h566-read en '(1)))))))
          (princ "\nKhông đọc được lý trình từ chữ mẫu. Giữ nguyên đăng ký.") nil )
        ( T (list lay en) )
      )
    )
  )
)

;; PLD's signed offset and tolerance qualify candidates before nearest is used.
(defun cpg-dong (tx dxs off / keep)
  (if (and (numberp tx) (numberp off) dxs)
    (progn
      (setq keep (kg-keep dxs (list tx) off))
      (if keep (cpg-near (+ tx off) (vl-sort keep '<)))
    )
  )
)

;; The Tinh KL page stores only its own KL list. Lý trình, Dóng TK and Bán
;; kính come from the one canonical common selection. *LT-* values are derived
;; compatibility aliases for legacy callers, never a second editable source.
(defun lt-gui-seed ()
  (setq *LT-KL* (cp-gui-names *LT-KL*))
  (setq *LT-TEXT* (tb-lay-list (gui-lay-get "Lý trình")))
  (if (/= (length *LT-TEXT*) 1) (setq *LT-TEXT* nil))
  (setq *LT-DONG* (tb-lay-list (gui-lay-get "Dóng TK")))
  (if (/= (length *LT-DONG*) 1) (setq *LT-DONG* nil))
  (setq *LT-RAD* *CPDG-RAD*)
  (setq *LT-PICK* nil)
)

(defun lt-gui-rows ()
  (list "Lý trình" "Dóng TK" "Khoảng cách X" "KL" "Bán kính")
)

(defun lt-gui-stat (lab)
  (cond
    ( (= lab "Lý trình") (gui-lay-get "Lý trình") )
    ( (= lab "Dóng TK") (gui-lay-get "Dóng TK") )
    ( (= lab "Khoảng cách X") (gui-dx-text) )
    ( (= lab "KL") (gui-lay-count "KL") )
    ( (= lab "Bán kính") (if (numberp *CPDG-RAD*) (rtos *CPDG-RAD* 2 3) "") )
    ( T "" )
  )
)

(defun lt-gui-fill ()
  (gui-lay-count-fill "f_kl" "KL")
)

;; Tính reads the same common station layers and radius as the geometry scans
;; and binds each row to its persisted registration: no Dóng TK layer, sample
;; pair or remembered calibration is consulted.
(defun lt-gui-run (/ p1 p2 box tlay klays perf total)
  (setq total (getvar "MILLISECS") perf total)
  (setq tlay (tb-lay-list (gui-lay-get "Lý trình")))
  (setq klays (cp-gui-names *LT-KL*))
  (setq perf (h566-perf "KL/gui-chuan-bi" perf))
  (cond
    ( (null tlay)
      (princ "\nChưa chọn layer chữ lý trình. Tính dừng, không ghi file.") )
    ( (null klays)
      (princ "\nChưa chọn layer KL. Tính dừng, không ghi file.") )
    ( T
      (setq p1 (vl-catch-all-apply 'getpoint
                  (list "\nGóc thứ nhất của vùng quét: ")))
      (cond
        ( (or (vl-catch-all-error-p p1) (null p1))
          (princ "\nChưa chọn vùng. Tính dừng, không ghi file.") )
        ( T
          (setq p2 (vl-catch-all-apply 'getcorner (list p1 "\nGóc còn lại: ")))
          (if (or (vl-catch-all-error-p p2) (null p2))
            (princ "\nChưa chọn góc thứ hai. Tính dừng, không ghi file.")
            (progn
              (setq p1 (trans p1 1 0) p2 (trans p2 1 0))
              (setq box
                (list (list (min (car p1) (car p2)) (min (cadr p1) (cadr p2)))
                      (list (max (car p1) (car p2)) (max (cadr p1) (cadr p2)))))
              (h566-perf "KL/chon-vung" perf)
              (cpg-export tlay klays box *CPDG-RAD*)
            )
          ) )
      ) )
  )
  (h566-perf "KL/tong-GUI-gom-chon-vung-va-hop-file" total)
  (princ)
)

