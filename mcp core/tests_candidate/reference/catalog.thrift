struct Item {
  1: required i32 id,
  4: required list<i16> values,
  8: required bool available,
  13: required string label,
  21: optional i64 stamp,
  29: optional binary data
}
service Catalog {
  Item lookup(1: required Item row)
}
