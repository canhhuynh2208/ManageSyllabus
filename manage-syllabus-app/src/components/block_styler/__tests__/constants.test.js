import {
  splitCreditCustomColumns,
  classifyScheduleActivity,
  buildScheduleDefaultColumns,
  buildScheduleDefaultWidthFormula,
  getDefaultWidthFormula,
} from '../constants';

describe('block_styler constants helpers', () => {
  test('splitCreditCustomColumns keeps single column in gridCols and splits >= 2 by type', () => {
    const single = [{ key: 'c1', column_type: 'text' }];
    expect(splitCreditCustomColumns(single)).toEqual({ gridCols: single, hybridCols: [] });

    const mixed = [
      { key: 'c1', column_type: 'int' },
      { key: 'c2', column_type: 'text' },
      { key: 'c3', column_type: 'decimal' },
    ];
    const res = splitCreditCustomColumns(mixed);
    expect(res.gridCols.map((c) => c.key)).toEqual(['c1', 'c3']);
    expect(res.hybridCols.map((c) => c.key)).toEqual(['c2']);
  });

  test('classifyScheduleActivity detects self_study, online, offline, and unknown', () => {
    expect(classifyScheduleActivity('Tự học (Self-study)')).toBe('self_study');
    expect(classifyScheduleActivity('Hoạt động trực tuyến (Online)')).toBe('online');
    expect(classifyScheduleActivity('Hoạt động trên lớp (Offline)')).toBe('offline');
    expect(classifyScheduleActivity('Thực tập doanh nghiệp')).toBe('');
  });

  test('buildScheduleDefaultColumns builds standard + custom activity column pairs', () => {
    const cols = buildScheduleDefaultColumns([
      { id: 1, name: 'Tự học' },
      { id: 9, name: 'Thực hành lab' },
    ]);
    const keys = cols.map((c) => c.key);
    expect(keys).toContain('col_self_act');
    expect(keys).toContain('col_self_hrs');
    expect(keys).toContain('col_act_9');
    expect(keys).toContain('col_hrs_9');
  });

  test('buildScheduleDefaultWidthFormula uses 2 for offline and 1.8 for others', () => {
    const formula = buildScheduleDefaultWidthFormula([
      { id: 1, name: 'Offline' },
      { id: 2, name: 'Online' },
    ]);
    expect(formula).toBe('0.85 2.6 0.9 2 0.65 1.8 0.65 1.3 1.3');
  });

  test('getDefaultWidthFormula handles exact, extra, truncated, unknown, and zero columns', () => {
    expect(getDefaultWidthFormula('credit', 0)).toBe('');
    expect(getDefaultWidthFormula('credit', 4)).toBe('3 3 3 3');
    expect(getDefaultWidthFormula('credit', 5)).toBe('3 3 3 3 1');
    expect(getDefaultWidthFormula('credit', 2)).toBe('3 3');
    expect(getDefaultWidthFormula('unknown_table', 3)).toBe('4 4 4');
  });
});
