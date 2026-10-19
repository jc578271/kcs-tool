kcs_gui : dialog {
  label = "Nhấp đúp tên để đăng ký";
  : row {
    : button {
      key = "tab_pld";
      label = "PLD";
      is_enabled = false;
    }
    : button {
      key = "tab_cpdg";
      label = "CPDG";
    }
    : button {
      key = "tab_lt";
      label = "Ly Trinh";
    }
  }
  : row {
    : column {
      : text {
        label = "Line";
      }
      : list_box {
        key = "lines";
        width = 54;
        height = 10;
      }
    }
    : column {
      : text {
        label = "Status";
      }
      : list_box {
        key = "stat";
        width = 36;
        height = 10;
      }
    }
    : column {
      : toggle {
        key = "giuak98";
        label = "dóng TK";
        value = "0";
      }
      : toggle {
        key = "bienk98";
        label = "biên k98";
        value = "0";
      }
      : toggle {
        key = "duongcu";
        label = "đường cũ";
        value = "0";
      }
      : toggle {
        key = "danhcap";
        label = "nối nét thấp";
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

cpdg_gui : dialog {
  label = "Nhấp đúp tên để đăng ký";
  : row {
    : button {
      key = "tab_pld";
      label = "PLD";
    }
    : button {
      key = "tab_cpdg";
      label = "CPDG";
      is_enabled = false;
    }
    : button {
      key = "tab_lt";
      label = "Ly Trinh";
    }
  }
  : row {
    : column {
      : text {
        label = "Mục";
      }
      : list_box {
        key = "lines";
        width = 18;
        height = 10;
      }
    }
    : column {
      : text {
        label = "Status";
      }
      : list_box {
        key = "stat";
        width = 36;
        height = 10;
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
      key = "run";
      label = "Quét";
    }
  }
}

lt_gui : dialog {
  label = "Nhấp đúp tên để đăng ký";
  : row {
    : button {
      key = "tab_pld";
      label = "PLD";
    }
    : button {
      key = "tab_cpdg";
      label = "CPDG";
    }
    : button {
      key = "tab_lt";
      label = "Ly Trinh";
      is_enabled = false;
    }
  }
  : row {
    : column {
      : text {
        label = "Mục";
      }
      : list_box {
        key = "lines";
        width = 18;
        height = 10;
      }
    }
    : column {
      : text {
        label = "Status";
      }
      : list_box {
        key = "stat";
        width = 36;
        height = 10;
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
      key = "run";
      label = "Tính";
    }
  }
}
