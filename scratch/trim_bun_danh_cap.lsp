(vl-load-com)
;; ---------------------------------------------------------------------------
;; c:TRIMBUN - strip mud-layer curve pieces that lie on the fill benches.
;; APPLOAD this file in a drawing you opened yourself, then run TRIMBUN.
;; The command never opens a drawing and never writes a drawing to disk.
;; It picks one mud entity and one bench entity to learn the two layer names,
;; then windows every cross-section, or takes the entire drawing on Enter.
;; ---------------------------------------------------------------------------

;; tb-triples groups a flat list of doubles into a list of xyz points.
(defun tb-triples (lst / out)
  (setq out '())
  (while (and lst (cdr lst) (cddr lst))
    (setq out (cons (list (car lst) (cadr lst) (caddr lst)) out))
    (setq lst (cdddr lst))
  )
  (reverse out)
)

;; tb-closed-p is T when the entity is a closed polyline or a closed spline.
;; Those are counted and left alone: a single-point break on a closed curve is
;; not a clean split, so the pieces could not be tracked afterwards.
(defun tb-closed-p (ent / ed typ f70)
  (setq ed (entget ent))
  (setq typ (cdr (assoc 0 ed)))
  (setq f70 (cdr (assoc 70 ed)))
  (if f70
    (cond
      ((= typ "LWPOLYLINE") (= 1 (logand 1 f70)))
      ((= typ "POLYLINE")
        (or (= 1 (logand 1 f70))
            (/= 0 (logand 8 f70))
            (/= 0 (logand 16 f70))
            (/= 0 (logand 64 f70))))
      ((= typ "SPLINE") (= 1 (logand 1 f70)))
      (T nil)
    )
    nil
  )
)

;; tb-near-p is T when pt sits within fuzz of any curve named in blist.
(defun tb-near-p (pt blist fuzz / hit bp)
  (setq hit nil)
  (foreach b blist
    (if (not hit)
      (progn
        (setq bp (vl-catch-all-apply 'vlax-curve-getClosestPointTo (list b pt)))
        (if (and (not (vl-catch-all-error-p bp)) bp (< (distance pt bp) fuzz))
          (setq hit T)
        )
      )
    )
  )
  hit
)

(defun c:TRIMBUN ( / olderr osmd cmdch dwn ans mud-sel bench-sel mud-ent bench-ent
                     med bed mtyp btyp mlay blay badch wc mtab btab mf70 bf70
                     p1 p2 flt ss i e lay mud-lst bench-lst
                     uopen fuzz cnt-erase cnt-closed
                     m b objm objb res tp qp pp params pl sdup dupq
                     pieces lastent newent ok pc mid sp ep isbench)

  ;; gate on the drawing name before anything is picked.
  ;; Only a name that contains the template marker asks. Any other drawing continues.
  (setq dwn (strcase (getvar "DWGNAME")))
  (setq ans "Yes")
  (if (vl-string-search "08_DTL_VNR" dwn)
    (progn
      (alert (strcat "The open drawing name contains 08_DTL_VNR."
                     "\nThat looks like the KCS template."
                     "\nThis command never writes the drawing to disk and never"
                     "\nopens a drawing. Answer Yes only for a copy you mean to edit."))
      (initget "Yes No")
      (setq ans (getkword "\nContinue? [Yes/No] <No>: "))
    )
  )

  (cond

    ;; gate 1 - the template name check defaults to No
    ( (/= ans "Yes")
      (princ "\nTRIMBUN cancelled. Nothing was changed.") )

    ;; gate 2 - the two sample picks define the two layer names, so nothing
    ;; else is read or edited until both are known
    ( (not (setq mud-sel (entsel "\nPick one mud-trace entity: ")))
      (princ "\nNothing picked for the mud layer. TRIMBUN stopped.") )
    ( (not (setq bench-sel (entsel "\nPick one bench entity: ")))
      (princ "\nNothing picked for the bench layer. TRIMBUN stopped.") )

    ;; gate 3 - both picks must be plain curves, on two different layers
    ( (progn
        (setq mud-ent (car mud-sel) bench-ent (car bench-sel))
        (setq med (entget mud-ent) bed (entget bench-ent))
        (setq mtyp (cdr (assoc 0 med)) btyp (cdr (assoc 0 bed)))
        (setq mlay (cdr (assoc 8 med)) blay (cdr (assoc 8 bed)))
        (or (= mtyp "INSERT") (= btyp "INSERT")))
      (alert "One pick is an INSERT. Blocks are not exploded here. TRIMBUN stopped.") )
    ( (= mlay blay)
      (alert "Both picks are on the same layer. TRIMBUN stopped.") )

    ;; gate 4 - a wildcard inside a layer name would make ssget match more
    ;; than the user asked for, and no escaper is written here
    ( (progn
        (setq badch nil)
        (foreach wc (list "|" "," "*" "?" "`")
          (if (or (vl-string-search wc mlay) (vl-string-search wc blay))
            (setq badch wc))
        )
        badch)
      (alert (strcat "A layer name holds a bar, a comma, a star, a question mark,"
                     "\nor a backtick. ssget would read it as a wildcard."
                     "\nTRIMBUN stopped.")) )

    ;; gate 5 - a frozen bench layer cannot be edited, and neither can a
    ;; frozen or locked mud layer
    ( (progn
        (setq mtab (tblsearch "LAYER" mlay) btab (tblsearch "LAYER" blay))
        (if (not (and mtab btab))
          T
          (progn
            (setq mf70 (cdr (assoc 70 mtab)) bf70 (cdr (assoc 70 btab)))
            (or (/= 0 (logand 1 mf70))
                (/= 0 (logand 1 bf70))
                (/= 0 (logand 4 mf70)))
          )
        ))
      (alert (strcat "A picked layer is frozen, or the mud layer is locked,"
                     "\nor a layer is missing from this drawing."
                     "\nTRIMBUN stopped.")) )

    ;; -----------------------------------------------------------------------
    ;; the edit
    ( T
      (setq p1 (getpoint "\nFirst corner, or Enter for the entire drawing: "))
      (if p1
        (setq p2 (getcorner p1 "\nOther corner: "))
      )
      (if (and p1 (not p2))
        (princ "\nNo second corner. TRIMBUN stopped.")
        (progn
          (setq flt (list (cons 0 "LINE,ARC,SPLINE,LWPOLYLINE,POLYLINE")
                          (cons 8 (strcat mlay "," blay))))
          (if p1
            (setq ss (ssget "C" p1 p2 flt))
            (setq ss (ssget "X" flt))
          )

          ;; capture both ename lists before any BREAK touches the drawing
          (setq mud-lst '() bench-lst '() i 0)
          (if ss
            (while (< i (sslength ss))
              (setq e (ssname ss i))
              (setq lay (cdr (assoc 8 (entget e))))
              (if (= lay mlay)
                (setq mud-lst (cons e mud-lst))
                (setq bench-lst (cons e bench-lst))
              )
              (setq i (1+ i))
            )
          )

          (if (or (null mud-lst) (null bench-lst))
            (princ "\nThe selection holds no mud curve, or no bench curve. TRIMBUN stopped.")
            (progn
              (setq olderr *error*)
              (setq osmd (getvar "OSMODE") cmdch (getvar "CMDECHO"))

              ;; an error inside the undo group must not leave a partial break
              (defun *error* (msg)
                (if (and msg (not (wcmatch (strcase msg) "*CANCEL*,*QUIT*")))
                  (princ (strcat "\nTRIMBUN stopped on error: " msg))
                )
                (if uopen
                  (progn
                    (setq uopen nil)
                    (vl-catch-all-apply 'command (list "_.UNDO" "_End"))
                    (vl-catch-all-apply 'command (list "_.U"))
                  )
                )
                (vl-catch-all-apply 'setvar (list "OSMODE" osmd))
                (vl-catch-all-apply 'setvar (list "CMDECHO" cmdch))
                (setq *error* olderr)
                (princ)
              )

              (setvar "OSMODE" 0)
              (setvar "CMDECHO" 0)
              (command "_.UNDO" "_Begin")
              (setq uopen T)

              ;; ponytail: 0.01 drawing units. A collinear overlap that
              ;; IntersectWith does not split is removed only when the piece
              ;; midpoint is within this distance. Raise the number if a real
              ;; bench sits slightly off the mud. Nested mud-times-bench scan,
              ;; no spatial index. A dot inside a layer name is still a wcmatch
              ;; wildcard; rejected names are only bar, comma, star, question
              ;; mark, and backtick.
              (setq fuzz 0.01)
              (setq cnt-erase 0 cnt-closed 0)

              (foreach m mud-lst
                (if (tb-closed-p m)
                  (setq cnt-closed (1+ cnt-closed))
                  (progn
                    (setq objm (vlax-ename->vla-object m))
                    (setq params '())

                    ;; every crossing of this mud curve with every bench curve
                    (foreach b bench-lst
                      (setq objb (vlax-ename->vla-object b))
                      (setq res (vl-catch-all-apply 'vlax-invoke
                                  (list objm 'IntersectWith objb 0)))
                      (if (not (vl-catch-all-error-p res))
                        (foreach tp (tb-triples res)
                          (setq qp (vl-catch-all-apply 'vlax-curve-getClosestPointTo
                                      (list m tp)))
                          (if (and (not (vl-catch-all-error-p qp)) qp)
                            (progn
                              (setq pp (vl-catch-all-apply 'vlax-curve-getParamAtPoint
                                          (list m qp)))
                              (if (and (not (vl-catch-all-error-p pp)) pp
                                       (> pp (+ (vlax-curve-getStartParam m) 1e-4))
                                       (< pp (- (vlax-curve-getEndParam m) 1e-4)))
                                ;; keep the snapped WCS point with its param: a
                                ;; LINE renormalises its own param space after a
                                ;; break, the point does not move
                                (setq params (cons (cons pp qp) params))
                              )
                            )
                          )
                        )
                      )
                    )

                    ;; drop params that land on the same break point
                    (setq pl '())
                    (foreach pp params
                      (setq sdup nil)
                      (foreach dupq pl
                        (if (< (abs (- (car dupq) (car pp))) 1e-6) (setq sdup T))
                      )
                      (if (not sdup) (setq pl (cons pp pl)))
                    )

                    (setq pieces (list m) ok T)
                    (if pl
                      (progn
                        ;; high param first, so the original ename stays the
                        ;; start-side piece and each peel-off is trackable
                        (setq pl (vl-sort pl (function (lambda (a b) (> (car a) (car b))))))
                        (while (and pl ok)
                          (setq pp (car pl) pl (cdr pl))
                          (setq sp (trans (cdr pp) 0 1))
                          (setq lastent (entlast))
                          (command "_.BREAK" m "_F" sp sp)
                          (setq newent (entlast))
                          (if (and (not (eq newent lastent))
                                   (= (cdr (assoc 8 (entget newent))) mlay))
                            (setq pieces (cons newent pieces))
                            (setq ok nil)
                          )
                        )
                      )
                    )

                    ;; erase a piece only when its midpoint lies on a bench and
                    ;; the piece is not one of the bench entities itself
                    (foreach pc pieces
                      (setq sp (vlax-curve-getStartParam pc))
                      (setq ep (vlax-curve-getEndParam pc))
                      (setq mid (vl-catch-all-apply 'vlax-curve-getPointAtDist
                                  (list pc (/ (+ (vlax-curve-getDistAtParam pc sp)
                                                 (vlax-curve-getDistAtParam pc ep)) 2.0))))
                      (if (vl-catch-all-error-p mid) (setq mid nil))
                      (setq isbench nil)
                      (foreach b bench-lst
                        (if (eq b pc) (setq isbench T))
                      )
                      (if (and mid (not isbench) (tb-near-p mid bench-lst fuzz))
                        (progn
                          (entdel pc)
                          (setq cnt-erase (1+ cnt-erase))
                        )
                      )
                    )
                  )
                )
              )

              (command "_.UNDO" "_End")
              (setq uopen nil)
              (setvar "OSMODE" osmd)
              (setvar "CMDECHO" cmdch)
              (setq *error* olderr)

              (princ (strcat "\nTRIMBUN erased " (itoa cnt-erase)
                             " mud pieces that lay on a bench, and left "
                             (itoa cnt-closed) " closed curves alone."))
              (princ "\nOne U reverts the whole group. Nothing was written to disk.")
            )
          )
        )
      )
    )
  )
  (princ)
)
