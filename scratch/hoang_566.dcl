kcs_gui : dialog {
  label = "GUI";
  : row {
    : list_box {
      key = "lines";
      width = 24;
      height = 10;
    }
    : column {
      : toggle {
        key = "trimbun";
        label = "TRIMBUN";
        value = "0";
      }
      : toggle {
        key = "k98bien";
        label = "K98BIEN";
        value = "0";
      }
      : toggle {
        key = "htcu";
        label = "HTCU";
        value = "0";
      }
      : toggle {
        key = "bocat";
        label = "BOCAT";
        value = "0";
      }
      : toggle {
        key = "k98giua";
        label = "K98GIUA";
        value = "0";
      }
    }
  }
  : row {
    : spacer {
    }
    : button {
      key = "close";
      label = "Đóng";
      is_cancel = true;
    }
    : button {
      key = "scan";
      label = "Thêm quét";
    }
  }
}
