print("=== MongoDB Server Version ===");
print("MongoDB v" + db.version());

print("\n=== Collections & Document Counts (ccs4406_tmall_analytics) ===");
db.getCollectionNames().sort().forEach(c => {
  print("  " + c + ": " + db[c].countDocuments({}));
});

print("\n=== Indexes on scored_pairs ===");
db.scored_pairs.getIndexes().forEach(i => {
  print("  " + i.name + " -> " + JSON.stringify(i.key) + (i.unique ? " [UNIQUE]" : ""));
});

print("\n=== Sample merchant_kpis Document (with embedded monthly_traffic) ===");
const m = db.merchant_kpis.findOne({eligible_50plus: true}, {_id: 0});
if (m && m.monthly_traffic) {
  m.monthly_traffic_months = m.monthly_traffic.length;
  m.monthly_traffic_sample = m.monthly_traffic.slice(0, 2);
  delete m.monthly_traffic;
}
print(JSON.stringify(m, null, 2));

print("\n=== Sample Top-1 scored_pairs Document ===");
const top1 = db.scored_pairs.find(
  {},
  {_id: 0, user_id: 1, merchant_id: 1, gbt_prob: 1, lr_prob: 1, rf_prob: 1, decile: 1, segment_name: 1, label: 1}
).sort({gbt_prob: -1}).limit(1).toArray()[0];
print(JSON.stringify(top1, null, 2));
