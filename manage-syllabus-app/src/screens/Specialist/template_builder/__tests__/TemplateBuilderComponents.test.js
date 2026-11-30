import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import TemplateStudioHeader from '../TemplateStudioHeader';
import SortableSubSectionRow from '../SortableSubSectionRow';

jest.mock('@dnd-kit/sortable', () => ({
  useSortable: () => ({
    attributes: {},
    listeners: {},
    setNodeRef: jest.fn(),
    transform: null,
    transition: null,
    isDragging: false,
  }),
}));

describe('TemplateStudioHeader', () => {
  test('renders sync status tag and submits renamed template on blur', () => {
    const onUpdateTemplateName = jest.fn();
    const onBack = jest.fn();

    render(
      <TemplateStudioHeader
        templateName="Mẫu 2025"
        version="1.0"
        syncStatus="unsaved"
        hasUnsavedChanges
        onBack={onBack}
        onUpdateTemplateName={onUpdateTemplateName}
        onReload={jest.fn()}
        onSaveManual={jest.fn()}
        onOpenAddMainModal={jest.fn()}
        onOpenHeaderFooterModal={jest.fn()}
        onOpenBulkSpacingModal={jest.fn()}
        onRollbackBulkSpacing={jest.fn()}
        onOpenDocxPreview={jest.fn()}
        onPublish={jest.fn()}
      />,
    );

    expect(screen.getByText('Chưa lưu thay đổi')).toBeInTheDocument();

    const nameInput = screen.getByDisplayValue('Mẫu 2025');
    fireEvent.change(nameInput, { target: { value: 'Mẫu 2026' } });
    fireEvent.blur(nameInput);
    expect(onUpdateTemplateName).toHaveBeenCalledWith('Mẫu 2026');
  });

  test('shows draft-specific tooltip and hides publish notice when template is not published', () => {
    render(
      <TemplateStudioHeader
        templateName="Mẫu Nháp"
        version="1.0"
        isPublished={false}
        syncStatus="unsaved"
        hasUnsavedChanges
        onBack={jest.fn()}
        onUpdateTemplateName={jest.fn()}
        onReload={jest.fn()}
        onSaveManual={jest.fn()}
        onOpenAddMainModal={jest.fn()}
        onOpenHeaderFooterModal={jest.fn()}
        onOpenBulkSpacingModal={jest.fn()}
        onRollbackBulkSpacing={jest.fn()}
        onOpenDocxPreview={jest.fn()}
        onPublish={jest.fn()}
      />,
    );

    expect(screen.getByText('Bản nháp')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Ban hành/i })).toBeInTheDocument();

    const saveBtn = screen.getByRole('button', { name: /Lưu thay đổi/i });
    fireEvent.mouseOver(saveBtn);
    return waitFor(() => {
      expect(screen.getByText(/Lưu bản nháp đề cương mẫu \(chưa ban hành\)/i)).toBeInTheDocument();
    });
  });
});

describe('SortableSubSectionRow', () => {
  test('edits subsection name and invokes style drawer callback', () => {
    const onUpdateName = jest.fn();
    const onOpenStyleDrawer = jest.fn();

    render(
      <SortableSubSectionRow
        sectionId="sec-1"
        sub={{ id: 'sub-1', name: 'Số tín chỉ', code: 'credit', type: 'reference', position: 1 }}
        block={{
          id: 10,
          block_type: 'reference',
          style_config: { title_style: { bold: true } },
          config: {},
        }}
        onUpdateName={onUpdateName}
        onOpenStyleDrawer={onOpenStyleDrawer}
        onRemove={jest.fn()}
      />,
    );

    const input = screen.getByDisplayValue('Số tín chỉ');
    fireEvent.change(input, { target: { value: 'Tín chỉ môn học' } });
    expect(onUpdateName).toHaveBeenCalledWith('sec-1', 'sub-1', 'Tín chỉ môn học', false);

    fireEvent.blur(input);
    expect(onUpdateName).toHaveBeenCalledWith('sec-1', 'sub-1', 'Tín chỉ môn học', true);

    const styleBtn = screen.getByRole('button', { name: /Định dạng/i });
    fireEvent.click(styleBtn);
    expect(onOpenStyleDrawer).toHaveBeenCalled();
  });
});
