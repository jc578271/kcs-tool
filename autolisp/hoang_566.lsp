;; ---------------------------------------------------------------------------
;; hoang_566.lsp is the unchanged APPLOAD entry. It loads the ordered source
;; modules named in *H566-MODULES*, relative to the folder holding this file.
;; Keep hoang_566.dcl next to this entry: gui-path and the modules use it.
;;
;; Location: an explicit *H566-LOAD-ROOT* wins. Otherwise the loader collects
;; existing hoang_566.lsp locations from the support search path and current
;; product/profile APPLOAD history. If neither finds a location, it checks the
;; documented C:/h566 installation. Conflicting discovered roots are refused
;; instead of guessed. If no location can be established, set *H566-LOAD-ROOT*
;; to the intended install folder (for example "D:/cty566/kcs-tool/autolisp")
;; and APPLOAD this entry again. The loader never
;; changes SECURELOAD, TRUSTEDPATHS or any search path.
;;
;; All module paths are checked before the first load. A missing module loads
;; nothing. A native load error stops later modules and leaves the load flag
;; nil; definitions and side effects from modules already loaded can remain in
;; the session. There is no transactional rollback and no command is cleared.
;; A load result of nil is not an error.
;;
;; APPLOAD by absolute path outside support paths is resolved from current
;; product/profile history when available. With no discovered root, C:/h566 is
;; the canonical fallback; for any other install, use *H566-LOAD-ROOT*. The trust
;; prompt for files outside TRUSTEDPATHS is a manual host policy decision.
;; ---------------------------------------------------------------------------

(vl-load-com)

(defun h566-loader-text-p (value)
  (and (= (type value) 'STR) (> (strlen value) 0)))

(defun h566-loader-native (path / out)
  (if (h566-loader-text-p path)
    (progn
      (setq out (vl-string-translate (chr 92) "/" path))
      (while (and (> (strlen out) 1) (= (substr out (strlen out) 1) "/"))
        (setq out (substr out 1 (1- (strlen out)))))
      out)))

(defun h566-loader-key (path)
  (if (h566-loader-text-p path)
    (strcase (h566-loader-native path))))

(defun h566-loader-parts (path / out part cut rest)
  (setq rest path out nil)
  (while (and rest (> (strlen rest) 0))
    (setq cut (vl-string-search "/" rest))
    (if cut
      (progn
        (setq out (cons (substr rest 1 cut) out))
        (setq rest (substr rest (+ cut 2))))
      (progn
        (setq out (cons rest out))
        (setq rest nil))))
  (reverse out))

(defun h566-loader-module-p (module / m parts bad part)
  (if (h566-loader-text-p module)
    (progn
      (setq m (h566-loader-native module))
      (setq parts (h566-loader-parts m))
      (setq bad nil)
      (foreach part parts
        (if (or (= part "") (= part ".") (= part ".."))
          (setq bad T)))
      (and (not bad)
           (/= (substr m 1 1) "/")
           (null (vl-string-search ":" m))
           (vl-filename-extension m)
           (= (strcase (vl-filename-extension m)) ".LSP")
           (> (strlen m) 5)))))

(defun h566-loader-join (root module)
  (strcat (h566-loader-native root) "/" (h566-loader-native module)))

(defun h566-loader-has-key (key dirs / hit dir)
  (setq hit nil)
  (foreach dir dirs
    (if (= key (h566-loader-key dir))
      (setq hit T)))
  hit)

(defun h566-loader-push (file dirs / hit dir key)
  (if (h566-loader-text-p file)
    (progn
      (setq hit (findfile (h566-loader-native file)))
      (if hit
        (progn
          (setq dir (vl-filename-directory hit))
          (if (and (h566-loader-text-p dir)
                   (findfile (strcat (h566-loader-native dir) "/hoang_566.lsp")))
            (progn
              (setq key (h566-loader-key dir))
              (if (not (h566-loader-has-key key dirs))
                (setq dirs (cons dir dirs)))))))))
  dirs)

(defun h566-loader-history (dirs / key prof n raw)
  (setq key (vlax-product-key))
  (setq prof (getvar "CPROFILE"))
  (if (and key prof)
    (progn
      (setq key (strcat "HKEY_CURRENT_USER" (chr 92) key (chr 92) "Profiles"
                        (chr 92) prof (chr 92) "Dialogs" (chr 92) "Appload"
                        (chr 92) "History"))
      (setq n 0)
      (setq raw (vl-registry-read key (strcat "File" (itoa n))))
      (while raw
        (if (and (= (type raw) 'STR)
                 (= (strcase (vl-filename-base raw)) "HOANG_566")
                 (vl-filename-extension raw)
                 (= (strcase (vl-filename-extension raw)) ".LSP"))
          (setq dirs (h566-loader-push raw dirs)))
        (setq n (1+ n))
        (setq raw (vl-registry-read key (strcat "File" (itoa n)))))))
  dirs)

(defun h566-loader-root (/ root dirs dir)
  (setq root *H566-LOAD-ROOT*)
  (if (h566-loader-text-p root)
    (progn
      (setq root (h566-loader-native root))
      (if (findfile (strcat root "/hoang_566.lsp"))
        root
        (progn
          (princ (strcat "\nH566: *H566-LOAD-ROOT* không chứa hoang_566.lsp: " root))
          nil)))
    (progn
      (setq dirs (h566-loader-push (findfile "hoang_566.lsp") nil))
      (setq dirs (h566-loader-history dirs))
      (if (null dirs)
        (setq dirs (h566-loader-push "C:/h566/hoang_566.lsp" dirs)))
      (cond
        ( (null dirs)
          (princ "\nH566: không xác định được thư mục chứa hoang_566.lsp.")
          (princ "\nĐặt *H566-LOAD-ROOT* bằng thư mục autolisp rồi APPLOAD lại.")
          nil )
        ( (cdr dirs)
          (princ "\nH566: nhiều thư mục chứa hoang_566.lsp, không tự chọn:")
          (foreach dir (reverse dirs) (princ (strcat "\n  " dir)))
          (princ "\nĐặt *H566-LOAD-ROOT* đúng thư mục autolisp rồi APPLOAD lại.")
          nil )
        ( T (car dirs) )))))

(defun h566-loader-plan (root modules / paths missing path module)
  (setq paths nil missing nil)
  (foreach module modules
    (if (h566-loader-module-p module)
      (progn
        (setq path (h566-loader-join root module))
        (setq paths (cons path paths))
        (if (null (findfile path))
          (setq missing (cons path missing))))
      (setq missing (cons (strcat "mục manifest không hợp lệ: " module) missing))))
  (if missing
    (progn
      (princ "\nH566: kiểm tra module thất bại; không nạp file nào:")
      (foreach path (reverse missing) (princ (strcat "\n  " path)))
      nil)
    (reverse paths)))

(defun h566-loader-load-all (paths / ok path res)
  (setq ok T)
  (foreach path paths
    (if ok
      (progn
        (setq res (vl-catch-all-apply 'load (list path)))
        (if (vl-catch-all-error-p res)
          (progn
            (princ (strcat "\nH566: lỗi nạp module " path ": "
                           (vl-catch-all-error-message res)))
            (princ "\nĐã dừng nạp tiếp. Các defun và side effect của module trước có thể còn trong phiên; không có rollback.")
            (setq ok nil))
          (setq ok T)))))
  ok)

(defun h566-loader-run (/ root paths ok)
  (setq *H566-LOAD-OK* nil)
  (vl-load-com)
  (setq root (h566-loader-root))
  (if root
    (progn
      (setq paths (h566-loader-plan root *H566-MODULES*))
      (if paths
        (progn
          (setq ok (h566-loader-load-all paths))
          (if ok
            (progn
              (setq *H566-LOAD-OK* T)
              (princ (strcat "\nH566: đã nạp " (itoa (length paths))
                             " module từ " root))))))))
  *H566-LOAD-OK*)

(setq *H566-MODULES*
  '("utils/entities.lsp"
    "functions/trim-select.lsp"
    "functions/trim-weld.lsp"
    "functions/trim-repair.lsp"
    "functions/lowline-run.lsp"
    "actions/danhcap.lsp"
    "functions/k98-side.lsp"
    "actions/bienk98.lsp"
    "functions/bocat-pack.lsp"
    "functions/bocat-records.lsp"
    "actions/bocat.lsp"
    "functions/kg-chain.lsp"
    "functions/registration-record.lsp"
    "functions/registration-box.lsp"
    "functions/registration-one.lsp"
    "actions/giuak98.lsp"
    "inputs/keys.lsp"
    "inputs/layers.lsp"
    "inputs/region.lsp"
    "screens/main.lsp"
    "screens/station.lsp"
    "screens/pld.lsp"
    "screens/kl.lsp"
    "screens/layers.lsp"
    "screens/conflict.lsp"
    "screens/snapshot.lsp"
    "functions/quantity-parse.lsp"
    "functions/quantity-shapes.lsp"
    "functions/quantity-rows.lsp"
    "functions/quantity-report.lsp"
    "functions/geometry-core.lsp"
    "functions/geometry-boundary.lsp"
    "functions/geometry-zoom.lsp"
    "functions/station-roles.lsp"
    "functions/k98-class.lsp"
    "functions/station-resolve.lsp"
    "functions/k98-layers.lsp"
    "actions/dongtk.lsp"
    "functions/dap-jobs.lsp"
    "functions/dap-audit.lsp"
    "functions/boundary-records.lsp"
    "functions/dap-topology.lsp"
    "functions/dap-trace.lsp"
    "actions/boundary.lsp"
    "functions/csv-parse.lsp"
    "functions/csv-export.lsp"))

(h566-loader-run)
