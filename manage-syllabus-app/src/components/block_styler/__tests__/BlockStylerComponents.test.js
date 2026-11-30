import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { message } from 'antd';
import StyleControls from '../StyleControls';
import BulkSpacingModal from '../BulkSpacingModal';
import BlockService from '../../../services/blockService';

jest.mock('../../../services/blockService', () => ({
  __esModule: true,
  default: {
    bulkSpacing: jest.fn(),
  },
}));

describe('StyleControls', () => {
  test('toggles bold, italic, underline flags in normal and neutralEmpty modes', () => {
    const onUpdate = jest.fn();
    render(
      <StyleControls
        style={{ bold: false }}
        defaultStyle={{ bold: false }}
        onUpdate={onUpdate}
        showSpacing
      />,
    );

    fireEvent.click(screen.getByRole('button', { name: /Đậm/i }));
    expect(onUpdate).toHaveBeenCalledWith('bold', true);
    expect(screen.getByText('Khoảng cách:')).toBeInTheDocument();

    onUpdate.mockClear();
    render(
      <StyleControls
        style={{ italic: true }}
        onUpdate={onUpdate}
        neutralEmpty
      />,
    );
    const italicButtons = screen.getAllByRole('button', { name: /Nghiêng/i });
    fireEvent.click(italicButtons[1]);
    expect(onUpdate).toHaveBeenCalledWith('italic', undefined);
  });
});

describe('BulkSpacingModal', () => {
  beforeEach(() => {
    jest.spyOn(message, 'warning').mockImplementation(() => {});
    jest.spyOn(message, 'success').mockImplementation(() => {});
    jest.spyOn(message, 'info').mockImplementation(() => {});
    jest.spyOn(message, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    jest.clearAllMocks();
    jest.restoreAllMocks();
  });

  test('warns when applying empty custom style, and applies reset mode successfully', async () => {
    BlockService.bulkSpacing.mockResolvedValue({
      updated_count: 2,
      affected_blocks: [{ id: 1, code: 'CREDIT', name: 'Tín chỉ', block_type: 'reference' }],
    });
    const onApplied = jest.fn();
    const onClose = jest.fn();

    render(
      <BulkSpacingModal
        open
        templateId={10}
        mainSections={[{ id: 1, position: 1, name: 'Thông tin chung', code: 'SEC_1' }]}
        blocks={[{ id: 1, code: 'CREDIT', name: 'Tín chỉ', block_type: 'reference' }]}
        onApplied={onApplied}
        onClose={onClose}
      />,
    );

    fireEvent.click(screen.getByRole('button', { name: /Áp dụng hàng loạt/i }));
    expect(message.warning).toHaveBeenCalled();
    expect(BlockService.bulkSpacing).not.toHaveBeenCalled();

    fireEvent.click(screen.getByLabelText(/Khôi phục về mặc định hết/i));
    fireEvent.click(screen.getByRole('button', { name: /Xem trước phạm vi/i }));

    await waitFor(() => {
      expect(screen.getByText(/Sẽ áp dụng cho 2 tiểu mục/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Khôi phục mặc định/i }));
    await waitFor(() => {
      expect(onApplied).toHaveBeenCalledWith(expect.objectContaining({ updated_count: 2 }));
      expect(onClose).toHaveBeenCalled();
    });
  }, 15000);

  test('renders spacing mode with presets and sends spacing payload', async () => {
    BlockService.bulkSpacing.mockResolvedValue({
      updated_count: 3,
      affected_blocks: [{ id: 1, code: 'CREDIT', name: 'Tín chỉ', block_type: 'reference' }],
    });
    const onApplied = jest.fn();
    const onClose = jest.fn();

    render(
      <BulkSpacingModal
        open
        templateId={10}
        mainSections={[{ id: 1, position: 1, name: 'Thông tin chung', code: 'SEC_1' }]}
        blocks={[{ id: 1, code: 'CREDIT', name: 'Tín chỉ', block_type: 'reference' }]}
        onApplied={onApplied}
        onClose={onClose}
      />,
    );

    fireEvent.click(screen.getByRole('radio', { name: /Khoảng cách hàng loạt/i }));
    fireEvent.click(screen.getByRole('button', { name: /Chuẩn NĐ 30\/2020/i }));
    fireEvent.click(screen.getByRole('button', { name: /Áp dụng hàng loạt/i }));

    await waitFor(() => {
      expect(BlockService.bulkSpacing).toHaveBeenCalledWith(10, {
        scope: 'all',
        scope_value: null,
        spacing: { line_spacing: 1.15, space_before_pt: 2, space_after_pt: 2 },
        overwrite: true,
        dry_run: false,
      });
      expect(onApplied).toHaveBeenCalledWith(expect.objectContaining({ updated_count: 3 }));
      expect(onClose).toHaveBeenCalled();
    });
  }, 15000);
});
