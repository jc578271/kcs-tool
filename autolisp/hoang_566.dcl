station_gui : dialog {
  label = "H566 - Lý trình";
  : row {
    : button {
      key = "tab_station";
      label = "Lý trình";
      is_enabled = false;
    }
    : button {
      key = "tab_pld";
      label = "Vẽ hình";
    }
    : button {
      key = "tab_kl";
      label = "Tính KL";
    }
  }
  : row {
    : text {
      label = "Lý trình";
      width = 14;
    }
    : text {
      key = "v_lytrinh";
      width = 28;
    }
    : button {
      key = "f_lytrinh";
      label = "Chọn";
      width = 10;
    }
  }
  : row {
    : text {
      label = "Dóng TK";
      width = 14;
    }
    : text {
      key = "v_dong";
      width = 28;
    }
    : button {
      key = "f_dong";
      label = "Chọn";
      width = 10;
    }
  }
  : row {
    : text {
      label = "Bán kính";
      width = 14;
    }
    : text {
      key = "v_rad";
      width = 28;
    }
    : button {
      key = "f_rad";
      label = "Nhập";
      width = 10;
    }
  }
  : row {
    : text {
      label = "Khoảng cách X";
      width = 14;
    }
    : text {
      key = "v_dx";
      width = 28;
    }
    : text {
      label = "chỉ đọc";
      width = 10;
    }
  }
  : row {
    : button {
      key = "clear_all";
      label = "Xóa tất cả";
    }
    : spacer {
    }
    : button {
      key = "close";
      label = "Đóng";
      is_cancel = true;
    }
  }
}

kcs_gui : dialog {
  label = "H566 - Vẽ hình";
  : row {
    : button {
      key = "tab_station";
      label = "Lý trình";
    }
    : button {
      key = "tab_pld";
      label = "Vẽ hình";
      is_enabled = false;
    }
    : button {
      key = "tab_kl";
      label = "Tính KL";
    }
  }
  : row {
    : text {
      label = "Đường tự nhiên";
      width = 16;
    }
    : text {
      key = "v_tunhien";
      width = 26;
    }
    : button {
      key = "f_tunhien";
      label = "Chọn";
      width = 10;
    }
  }
  : row {
    : text {
      label = "Nối nét thấp";
      width = 16;
    }
    : list_box {
      key = "f_noinet";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = false;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : text {
      label = "K98";
      width = 16;
    }
    : list_box {
      key = "f_k98";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = false;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : text {
      label = "Lề GC";
      width = 16;
    }
    : list_box {
      key = "f_legec";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = false;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : text {
      label = "Mặt đường";
      width = 16;
    }
    : list_box {
      key = "f_matduong";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = false;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : button {
      key = "op_giuak98";
      label = "dóng TK";
    }
    : button {
      key = "op_bienk98";
      label = "mở rộng đáy k98";
    }
  }
  : row {
    : button {
      key = "op_danhcap";
      label = "nối nét thấp";
    }
    : button {
      key = "op_cpdg";
      label = "cpdg";
    }
  }
  : row {
    : button {
      key = "clear_all";
      label = "Xóa tất cả";
    }
    : spacer {
    }
    : button {
      key = "close";
      label = "Đóng";
      is_cancel = true;
    }
  }
}

lt_gui : dialog {
  label = "H566 - Tính KL";
  : row {
    : button {
      key = "tab_station";
      label = "Lý trình";
    }
    : button {
      key = "tab_pld";
      label = "Vẽ hình";
    }
    : button {
      key = "tab_kl";
      label = "Tính KL";
      is_enabled = false;
    }
  }
  : row {
    : text {
      label = "KL";
      width = 16;
    }
    : list_box {
      key = "f_kl";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = false;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : button {
      key = "run";
      label = "Tính";
    }
    : spacer {
    }
    : button {
      key = "clear_all";
      label = "Xóa tất cả";
    }
    : button {
      key = "close";
      label = "Đóng";
      is_cancel = true;
    }
  }
}

layers_gui : dialog {
  label = "Danh sách layer đã chọn";
  : text {
    key = "lay_title";
    label = "Layer";
  }
  : list_box {
    key = "layers";
    width = 40;
    height = 12;
    multiple_select = false;
  }
  : row {
    : button {
      key = "add";
      label = "Thêm";
    }
    : button {
      key = "clear";
      label = "Xóa hết";
    }
    : spacer {
    }
    : button {
      key = "close";
      label = "Đóng";
      is_cancel = true;
    }
  }
}

common_conflict : dialog {
  label = "Chọn bộ lý trình";
  : text {
    label = "Bộ lý trình PLD và Ly trinh cũ khác nhau. Chọn một bộ.";
  }
  : text {
    key = "c_pld";
    label = "PLD:";
    width = 60;
  }
  : text {
    key = "c_lt";
    label = "Ly trinh cu:";
    width = 60;
  }
  : row {
    : button {
      key = "use_pld";
      label = "Dùng PLD";
    }
    : button {
      key = "use_lt";
      label = "Dùng Ly trinh cu";
    }
    : spacer {
    }
    : button {
      key = "cancel";
      label = "Hủy";
      is_cancel = true;
    }
  }
}
