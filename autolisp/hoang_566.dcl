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
    : button {
      key = "c_lytrinh";
      label = "Xóa";
      width = 8;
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
    : button {
      key = "c_dong";
      label = "Xóa";
      width = 8;
    }
  }
  : row {
    : text {
      label = "Text TK";
      width = 14;
    }
    : text {
      key = "v_texttk";
      width = 28;
    }
    : button {
      key = "f_texttk";
      label = "Chọn";
      width = 10;
    }
    : button {
      key = "c_texttk";
      label = "Xóa";
      width = 8;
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
    : button {
      key = "op_dangky";
      label = "Đăng ký";
    }
  }
  : row {
    : text {
      label = "Dóng - lý trình";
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
    : text {
      label = "Dóng - Text TK";
      width = 14;
    }
    : text {
      key = "v_dx_tk";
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
      label = "Taluy";
      width = 16;
    }
    : list_box {
      key = "f_taluy";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = true;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : text {
      label = "Đáy đắp";
      width = 16;
    }
    : list_box {
      key = "f_daydap";
      width = 8;
      height = 2;
      fixed_width = true;
      fixed_height = true;
      multiple_select = true;
    }
    : text {
      label = "layer";
    }
  }
  : row {
    : text {
      label = "Bo K95";
      width = 16;
    }
    : list_box {
      key = "f_bok95";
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
      key = "op_bienk98";
      label = "mở rộng đáy k98";
    }
    : button {
      key = "op_morongbienk98";
      label = "Mở rộng biên K98";
    }
  }
  : row {
    : button {
      key = "op_danhcap";
      label = "nối nét thấp";
    }
    : button {
      key = "op_bok98";
      label = "bo k98";
    }
    : button {
      key = "op_bolopdap";
      label = "bo lớp đắp";
    }
    : button {
      key = "op_cpdg";
      label = "cpdg";
    }
  }
  : row {
    : button {
      key = "op_dongtk";
      label = "Vẽ dóng TK";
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
    : button {
      key = "run";
      label = "Tính";
    }
  }
  : row {
    : button {
      key = "op_quad_coords";
      label = "Quét X/cao độ";
    }
  }
  : row {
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
      key = "remove";
      label = "Xóa";
    }
    : button {
      key = "add";
      label = "Thêm";
    }
  }
  : row {
    : button {
      key = "clear";
      label = "Xóa hết";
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
