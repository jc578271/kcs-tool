kcs_gui : dialog {
  label = "Nhấp đúp tên để đăng ký";
  : row {
    : column {
      : text {
        label = "Line";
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
        width = 22;
        height = 10;
      }
    }
    : column {
      : toggle {
        key = "trimbun";
        label = "đánh cấp";
        value = "0";
      }
      : toggle {
        key = "k98bien";
        label = "biên k98";
        value = "0";
      }
      : toggle {
        key = "htcu";
        label = "hiện trạng";
        value = "0";
      }
      : toggle {
        key = "k98giua";
        label = "giữa k98";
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
