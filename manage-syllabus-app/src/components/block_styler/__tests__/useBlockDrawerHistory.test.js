import { renderHook, act } from '@testing-library/react';
import { message } from 'antd';
import { useBlockDrawerHistory, areObjectsEqual } from '../useBlockDrawerHistory';

describe('areObjectsEqual', () => {
  test('ignores empty/null/undefined values and compares remaining keys', () => {
    expect(areObjectsEqual({ bold: true, color: '' }, { bold: true, color: null })).toBe(true);
    expect(areObjectsEqual({ bold: true }, { bold: false })).toBe(false);
    expect(areObjectsEqual(null, undefined)).toBe(true);
    expect(areObjectsEqual({ a: 1 }, null)).toBe(false);
  });
});

describe('useBlockDrawerHistory', () => {
  beforeEach(() => {
    jest.useFakeTimers();
    jest.spyOn(message, 'info').mockImplementation(() => {});
  });

  afterEach(() => {
    jest.clearAllTimers();
    jest.useRealTimers();
    jest.restoreAllMocks();
  });

  const baseBlock = {
    id: 101,
    code: 'CREDIT',
    style_config: { title_style: { bold: true }, content_style: { font_size_pt: 12 } },
    config: { table_code: 'credit', display_type: 'TABLE', text_format: 'INLINE' },
  };

  test('initializes state from block and tracks isDirty on edits', () => {
    const { result } = renderHook(() =>
      useBlockDrawerHistory({
        block: baseBlock,
        blockLayout: { label_overrides: { credit: { credit_total: 'Tổng TC' } } },
        customColumns: [{ id: 1, table_code: 'credit', label: 'Ghi chú' }],
        isOpen: true,
        tableCode: 'credit',
        isDisplayTypeSupported: true,
      }),
    );

    expect(result.current.titleStyle).toEqual({ bold: true });
    expect(result.current.contentStyle).toEqual({ font_size_pt: 12 });
    expect(result.current.tableLabelOverrides).toEqual({ credit_total: 'Tổng TC' });
    expect(result.current.draftCustomColumns).toHaveLength(1);
    expect(result.current.isDirty).toBe(false);

    act(() => {
      result.current.setTitleStyle({ bold: true, italic: true });
    });
    expect(result.current.isDirty).toBe(true);
  });

  test('regression: changing customColumns array reference while open does not wipe user edits', () => {
    const { result, rerender } = renderHook(
      (props) => useBlockDrawerHistory(props),
      {
        initialProps: {
          block: baseBlock,
          blockLayout: {},
          customColumns: [],
          isOpen: true,
          tableCode: 'credit',
          isDisplayTypeSupported: true,
        },
      },
    );

    act(() => {
      result.current.setTitleStyle({ bold: false, color: '#C00000' });
    });
    expect(result.current.titleStyle).toEqual({ bold: false, color: '#C00000' });

    rerender({
      block: baseBlock,
      blockLayout: {},
      customColumns: [],
      isOpen: true,
      tableCode: 'credit',
      isDisplayTypeSupported: true,
    });

    expect(result.current.titleStyle).toEqual({ bold: false, color: '#C00000' });
    expect(result.current.isDirty).toBe(true);
  });

  test('supports debounced undo/redo via handleUndo and Ctrl+Z', () => {
    const { result } = renderHook(() =>
      useBlockDrawerHistory({
        block: baseBlock,
        blockLayout: {},
        customColumns: [],
        isOpen: true,
        tableCode: 'credit',
        isDisplayTypeSupported: true,
      }),
    );

    act(() => {
      result.current.setDisplayType('TEXT');
    });
    act(() => {
      jest.advanceTimersByTime(400);
    });
    expect(result.current.canUndo).toBe(true);

    act(() => {
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'z', ctrlKey: true }));
    });
    act(() => {
      jest.advanceTimersByTime(100);
    });
    expect(result.current.displayType).toBe('TABLE');
    expect(result.current.canRedo).toBe(true);

    act(() => {
      result.current.handleRedo();
    });
    act(() => {
      jest.advanceTimersByTime(100);
    });
    expect(result.current.displayType).toBe('TEXT');
  });
});
