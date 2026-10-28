

;; cp-reg-one replaces one station's marker set. It reads the original guide's
;; first/last endpoints only, orders them by Y, and refuses a degenerate or
;; non-unique-upper guide. New dots and tag are created before the previous
;; valid set for the same pair key is retired; a failed attempt removes only
;; its own entities. No source entity is modified. Every refusal prints one
;; reason-coded line with the pair handles, so a native retry names the branch.
(defun cp-reg-one (guide station / ed ted segs pts a b top bot axis olay tlay
                   stag sguide ident hb it layer clayer key old en made
                   tagh dhalf dt db tg done txt marks roles safe fault)
  (if (and (h566-radius-p *CPDG-RAD*)
           (cp-source-visible-p guide) (cp-source-visible-p station)
           (cp-reg-same-space guide station))
    (progn
  (setq ed (h566-read guide '(0 5 8 -3)))
  (setq ted (if (= (type station) 'ENAME) (h566-read station '(1 5 8 40)) nil))
  (setq txt (if ted (cdr (assoc 1 ted))))
  (setq segs (if (and (cp-source-visible-p guide) (cp-source-visible-p station)
                      (not (cp-reg-app-of ed))) (tb-segs guide)))
  (setq pts (if segs (kg-chain segs)))
  (if (or (null pts) (null (cdr pts)))
    (progn
      (cp-reg-say "gốc dóng không có chuỗi thẳng hai đầu (block, cung hoặc đa giác cong)"
                  (cdr (assoc 5 ed)) (if ted (cdr (assoc 5 ted))) txt)
      nil)
    (progn
      (setq a (car pts) b (car (reverse pts)))
      (if (> (cadr a) (cadr b)) (setq top a bot b) (setq top b bot a))
      (setq axis (kg-chain-x pts))
      (setq olay (cdr (assoc 8 ed))
            tlay (cdr (assoc 8 ted))
            stag (cdr (assoc 5 ted))
            sguide (cdr (assoc 5 ed))
            ident (cdr (assoc 1 ted)))
      (if (or (null olay) (null tlay)
              (null stag) (null sguide)
              (not (= (type stag) 'STR)) (not (= (type sguide) 'STR))
              (not (numberp axis))
              (<= (abs (- (cadr top) (cadr bot))) 1e-8)
              (<= (distance (cp-reg-xy top) (cp-reg-xy bot)) 1e-8))
        (progn
          (cp-reg-say "thiếu handle/X trục hoặc dóng trùng đầu"
                      sguide stag txt)
          nil)
        (progn
          ;; Dot size follows the station text: half its positive DXF 40,
          ;; else half its box height, else half TEXTSIZE (2.5 fallback).
          (setq hb (cdr (assoc 40 ted)))
          (if (not (and (numberp hb) (> hb 0.0)))
            (progn
              (setq it (vl-catch-all-apply 'bc-ent-box (list station)))
              (if (and (not (vl-catch-all-error-p it)) (listp it))
                (setq hb (- (nth 4 it) (nth 2 it))))
            )
          )
          (if (not (and (numberp hb) (> hb 0.0)))
            (setq hb (getvar "TEXTSIZE")))
          (if (not (and (numberp hb) (> hb 0.0))) (setq hb 2.5))
          (setq tagh (/ hb 2.0) dhalf (* 0.02 tagh))
          (setq layer (tb-h566-lay "lytrinh")
                clayer (tb-h566-lay "vongtron"))
          (setq key (strcat stag "|" sguide))
          ;; One decoded marker scan per row, or the batch index when the
          ;; command already owns one. The scan is the expensive database read,
          ;; so it must not happen twice here or once per row in a batch.
          (setq marks (if *REG-BATCH* *REG-MARKS* (cp-reg-marks)))
          (setq old (cp-reg-owned-of marks key nil))
          ;; The global index includes remote contradictions. Never retire by
          ;; proximity/layer alone, across spaces, or from protected layers.
          (setq roles nil safe T)
          (foreach m marks
            (if (= (car m) key)
              (progn
                (if (or (member (cadr m) roles)
                        (not (cp-reg-same-space guide (caddr m)))
                        (cp-lay-bad (cdr (assoc 8 (h566-read (caddr m) (quote (8)))))))
                  (setq safe nil))
                (setq roles (cons (cadr m) roles)))))
          ;; Create the replacement set first.
          (setq made nil done (and safe (not (cp-lay-bad layer))
                                   (not (cp-lay-bad clayer))))
          (if (not done)
            (cp-reg-say
              (strcat "layer đầu ra không dùng được (khóa/đóng băng/không có): "
                      (if (= (type layer) 'STR) layer "nil"))
              sguide stag txt)
          )
          (if done
            (progn
              (setq dt (vl-catch-all-apply (quote cp-reg-dot)
                         (list layer top dhalf stag sguide olay tlay ident top bot axis "TOP")))
              (if (vl-catch-all-error-p dt) (setq fault dt dt nil))
              (if dt (setq made (cons dt made)))
              (setq db (vl-catch-all-apply (quote cp-reg-dot)
                         (list layer bot dhalf stag sguide olay tlay ident top bot axis "BOTTOM")))
              (if (vl-catch-all-error-p db) (setq fault db db nil))
              (if db (setq made (cons db made)))
              (setq done (and dt db))
              (if (not done)
                (cp-reg-say
                  (strcat "entmake/XDATA chấm "
                          (if (null dt) "trên" "dưới") " thất bại")
                  sguide stag txt)
              )
            )
          )
          (if done
            (progn
              (setq tg (vl-catch-all-apply (quote cp-reg-tag-put)
                         (list clayer top *CPDG-RAD* stag sguide olay tlay ident bot axis)))
              (if (vl-catch-all-error-p tg) (setq fault tg tg nil))
              (if tg (setq made (cons tg made)) (setq done nil))
            )
          )
          ;; entmake uses the current drawing space. A mismatch removes only
          ;; this attempt, without switching layouts or touching the old set.
          (if done
            (foreach en made
              (if (not (cp-reg-same-space guide en)) (setq done nil))))
          (if done
            (progn
              ;; Retire only this key's previous owned set, and only now.
              (foreach en old
                (if (and (h566-live-p en) (not (member en made))) (entdel en))
              )
              ;; A batch keeps its one index current with the set just written,
              ;; so the next row does not rescan the whole database.
              (if *REG-BATCH*
                (progn
                  (setq *REG-MARKS* (cp-reg-marks-set *REG-MARKS* old key
                                       stag sguide olay tlay ident top bot axis
                                       dt db tg))

                )
              )
              T)
            (progn
              (foreach en made (if (h566-live-p en) (entdel en)))
              (if fault (h566-stop "tạo marker bị hủy/lỗi; đã bỏ bộ mới, giữ bộ cũ."))
              nil)
          )
        )
      )
    )
  )
    )
    (progn (cp-reg-say "bán kính chưa hợp lệ hoặc nguồn không hiển thị" nil nil nil) nil))
)