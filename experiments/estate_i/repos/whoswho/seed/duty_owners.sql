-- Loaded into the paging tool, so that a page finds the right group.
DELETE FROM duty_owner;
INSERT INTO duty_owner (program, group_handle) VALUES
  ('bowline', 'grp-lyra'),
  ('sheetbend', 'grp-lyra'),
  ('carrick', 'grp-lyra'),
  ('prusik', 'grp-cygnus'),
  ('klemheist', 'grp-cygnus'),
  ('clovehitch', 'grp-cygnus'),
  ('munter', 'grp-perseus'),
  ('bachmann', 'grp-perseus'),
  ('turkshead', 'grp-perseus'),
  ('zeppelin', 'grp-draco'),
  ('constrictor', 'grp-draco'),
  ('sheepshank', 'grp-draco');
