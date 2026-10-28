

;; cp-reg-app creates the H566REG app id once. regapp itself errors when the
;; id already exists, so the table is checked first.
;; One rule for the shared radius: finite and positive, with no size cutoff.
(defun h566-radius-p (v / ok)
  (and (numberp v) (> v 0.0)
       (not (vl-catch-all-error-p
              (setq ok (vl-catch-all-apply '- (list v v)))))
       (= ok 0.0)))

(defun cp-reg-app ()
  (if (not (tblsearch "APPID" "H566REG"))
    (regapp "H566REG")
  )
  T
)

;; cp-reg-xdata marks one owned output entity: the two endpoint dots, the H566
;; tag and the optional drawn guide. The payload is the durable identity:
;; schema, role, station/source handles (the pair key), original layer, station
;; layer and text, both original endpoints and the calibrated axis X. A
;; registered marker survives save/reopen because it is only XDATA on entities
;; this tool owns.
;; One (-3 ...) pair, ready to be appended to an entmake list as one element.
(defun cp-reg-xdata (role stag sguide olay tlay ident top bot axis)
  (list (list -3 (list "H566REG"
                       (cons 1000 "V2")
                       (cons 1000 role)
                       (cons 1000 stag)
                       (cons 1000 sguide)
                       (cons 1000 olay)
                       (cons 1000 tlay)
                       (cons 1000 ident)
                       (cons 1010 top)
                       (cons 1010 bot)
                       (cons 1040 axis))))
)

;; cp-reg-app-of returns the H566REG xdata list of one entity, or nil. Native
;; The decoded reader wraps the app list one level deeper than the entmake data does.
(defun cp-reg-app-of (ed / xd apps hit a)
  (setq xd (assoc -3 ed))
  (if (and xd (listp (cdr xd)))
    (progn
      (setq apps (if (= (type (car (cdr xd))) 'STR)
                     (list (cdr xd))
                     (cdr xd)))
      (foreach a apps
        (if (and (listp a) (= (car a) "H566REG")) (setq hit a))
      )
    )
  )
  hit
)

;; cp-reg-pt-p is a finite XY point from XDATA.
(defun cp-reg-pt-p (p)
  (and (listp p) (numberp (car p)) (numberp (cadr p)))
)

;; cp-reg-xy drops Z from a stored endpoint.
(defun cp-reg-xy (p)
  (list (car p) (cadr p))
)

;; GetXData returns SafeArrays, sometimes wrapped in Variants; points are arrays.
(defun cp-reg-com-val (v)
  (cond
    ((= (type v) 'VARIANT) (cp-reg-com-val (vlax-variant-value v)))
    ((= (type v) 'SAFEARRAY) (vlax-safearray->list v))
    (T v)))

;; Read only owned-marker metadata, not source geometry. Nil means the caller
;; must stop the operation; a successful no-app read still returns type/layer.
(defun cp-reg-com-data (obj / codes vals app bad)
  (vla-GetXData obj "H566REG" 'codes 'vals)
  (setq codes (cp-reg-com-val codes) vals (cp-reg-com-val vals))
  (if (and (listp codes) (listp vals) (= (length codes) (length vals))
           (or (null codes) (and (= (car codes) 1001)
                                (= (cp-reg-com-val (car vals)) "H566REG"))))
    (progn
      (if codes
        (progn
          (setq app (list "H566REG") codes (cdr codes) vals (cdr vals))
          (while codes
            (if (numberp (car codes))
              (setq app (cons (cons (car codes) (cp-reg-com-val (car vals))) app))
              (setq bad T))
            (setq codes (cdr codes) vals (cdr vals)))
          (setq app (reverse app))))
      (if (not bad) (list T app)))))

(defun cp-reg-com-ed (en / obj xd etyp layer)
  (setq obj (vlax-ename->vla-object en) xd (cp-reg-com-data obj)
        etyp (vla-get-ObjectName obj)
        etyp (cond ((= etyp "AcDbText") "TEXT")
                   ;; SOLID shares AcDbTrace metadata; ssget excludes TRACE.
                   ((or (= etyp "AcDbSolid") (= etyp "AcDbTrace")) "SOLID")
                   ((= etyp "AcDbLine") "LINE")
                   ((= etyp "AcDbCircle") "CIRCLE"))
        layer (vla-get-Layer obj))
  (if (and xd etyp (= (type layer) 'STR))
    (append (list (cons 0 etyp) (cons 8 layer))
            (if (cadr xd) (list (list -3 (cadr xd)))))))