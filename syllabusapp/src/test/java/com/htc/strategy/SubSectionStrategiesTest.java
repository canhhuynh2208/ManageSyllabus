package com.htc.strategy;

import com.htc.pojo.SyllabusesAttributegroup;
import com.htc.pojo.SyllabusesAttributevalue;
import com.htc.pojo.SyllabusesReferencesubsection;
import com.htc.pojo.SyllabusesSelectionsubsection;
import com.htc.pojo.SyllabusesSubsection;
import com.htc.pojo.SyllabusesSubsectionattributevalue;
import com.htc.pojo.SyllabusesTablesubsection;
import com.htc.pojo.SyllabusesTemplateselectionsubsection;
import com.htc.pojo.SyllabusesTemplatetablesubsection;
import com.htc.pojo.SyllabusesTemplatetextsubsection;
import com.htc.pojo.SyllabusesTextsubsection;
import com.htc.repository.AttributeGroupRepository;
import com.htc.repository.ReferenceSubSectionRepository;
import com.htc.repository.SelectionSubSectionRepository;
import com.htc.repository.SubSectionAttributeValueRepository;
import com.htc.repository.TableSubSectionRepository;
import com.htc.repository.TemplateSelectionRepository;
import com.htc.repository.TemplateTableRepository;
import com.htc.repository.TemplateTextRepository;
import com.htc.repository.TextSubSectionRepository;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class SubSectionStrategiesTest {

    @Mock private TextSubSectionRepository textSubSectionRepo;
    @Mock private TemplateTextRepository templateTextRepo;
    @InjectMocks private TextSubSectionStrategy textStrategy;

    @Mock private TableSubSectionRepository tableSubSectionRepo;
    @Mock private TemplateTableRepository templateTableRepo;
    @InjectMocks private TableSubSectionStrategy tableStrategy;

    @Mock private SelectionSubSectionRepository selectionSubSectionRepo;
    @Mock private SubSectionAttributeValueRepository subSectionAttributeValueRepo;
    @Mock private TemplateSelectionRepository templateSelectionRepo;
    @Mock private AttributeGroupRepository attributeGroupRepo;
    @InjectMocks private SelectionSubSectionStrategy selectionStrategy;

    @Mock private ReferenceSubSectionRepository refRepo;
    @InjectMocks private ReferenceSubSectionStrategy referenceStrategy;

    @Test
    void customSubRegistry_registersAndResolvesStrategies() {
        CustomSubSectionStrategy s1 = mock(CustomSubSectionStrategy.class);
        when(s1.getType()).thenReturn("text");
        CustomSubRegistry registry = new CustomSubRegistry(List.of(s1));

        assertSame(s1, registry.get("text"));
        assertNull(registry.get("unknown"));
    }

    @Test
    void textStrategy_cloneData_prefersNewTemplateDisplayModeAndPlaceholder() {
        SyllabusesTextsubsection oldText = new SyllabusesTextsubsection(1L);
        oldText.setContent("Old content");
        oldText.setDisplayMode("textarea");
        oldText.setPlaceHolder("Old placeholder");
        when(textSubSectionRepo.findById(1L)).thenReturn(Optional.of(oldText));

        SyllabusesTemplatetextsubsection newTplText = new SyllabusesTemplatetextsubsection(2L);
        newTplText.setDisplayMode("richtext");
        newTplText.setPlaceHolder("New placeholder");
        when(templateTextRepo.findById(2L)).thenReturn(Optional.of(newTplText));

        SyllabusesSubsection newSub = new SyllabusesSubsection(99L);
        textStrategy.cloneData(1L, 2L, newSub);

        ArgumentCaptor<SyllabusesTextsubsection> captor = ArgumentCaptor.forClass(SyllabusesTextsubsection.class);
        verify(textSubSectionRepo).save(captor.capture());
        assertEquals(99L, captor.getValue().getSubsectionPtrId());
        assertEquals("Old content", captor.getValue().getContent());
        assertEquals("richtext", captor.getValue().getDisplayMode());
        assertEquals("New placeholder", captor.getValue().getPlaceHolder());
    }

    @Test
    void textStrategy_cloneData_missingOldText_throwsRuntimeException() {
        when(textSubSectionRepo.findById(1L)).thenReturn(Optional.empty());
        SyllabusesSubsection newSub = new SyllabusesSubsection(99L);

        assertThrows(RuntimeException.class, () -> textStrategy.cloneData(1L, 2L, newSub));
    }

    @Test
    void textStrategy_initNewData_missingTemplate_returnsWithoutSaving() {
        when(templateTextRepo.findById(5L)).thenReturn(Optional.empty());
        textStrategy.initNewData(5L, new SyllabusesSubsection(99L));

        verify(textSubSectionRepo, never()).save(any());
    }

    @Test
    void tableStrategy_cloneData_nullTableJson_usesDefaultEmptyJson() {
        SyllabusesTablesubsection oldTable = new SyllabusesTablesubsection(1L);
        oldTable.setData(null);
        when(tableSubSectionRepo.findById(1L)).thenReturn(Optional.of(oldTable));

        tableStrategy.cloneData(1L, new SyllabusesSubsection(50L));

        ArgumentCaptor<SyllabusesTablesubsection> captor = ArgumentCaptor.forClass(SyllabusesTablesubsection.class);
        verify(tableSubSectionRepo).save(captor.capture());
        assertEquals("{\"columns\":[],\"rows\":[]}", captor.getValue().getData());
    }

    @Test
    void tableStrategy_initNewData_copiesTemplateJson() {
        SyllabusesTemplatetablesubsection tplTable = new SyllabusesTemplatetablesubsection(3L);
        tplTable.setTableSchema("{\"columns\":[\"A\"],\"rows\":[]}");
        when(templateTableRepo.findById(3L)).thenReturn(Optional.of(tplTable));

        tableStrategy.initNewData(3L, new SyllabusesSubsection(60L));

        ArgumentCaptor<SyllabusesTablesubsection> captor = ArgumentCaptor.forClass(SyllabusesTablesubsection.class);
        verify(tableSubSectionRepo).save(captor.capture());
        assertEquals(60L, captor.getValue().getSubsectionPtrId());
        assertEquals("{\"columns\":[\"A\"],\"rows\":[]}", captor.getValue().getData());
    }

    @Test
    void selectionStrategy_cloneData_clonesSelectionAndAttributeRelations() {
        SyllabusesAttributegroup group = new SyllabusesAttributegroup(7L);
        SyllabusesSelectionsubsection oldSel = new SyllabusesSelectionsubsection(10L);
        oldSel.setAttributeGroupId(group);
        when(selectionSubSectionRepo.findById(10L)).thenReturn(Optional.of(oldSel));
        when(selectionSubSectionRepo.save(any())).thenAnswer(inv -> inv.getArgument(0));

        SyllabusesSubsectionattributevalue oldRel = new SyllabusesSubsectionattributevalue();
        oldRel.setAttributeValueId(new SyllabusesAttributevalue(88L));
        when(subSectionAttributeValueRepo.findBySubsectionId(oldSel)).thenReturn(List.of(oldRel));

        selectionStrategy.cloneData(10L, new SyllabusesSubsection(70L));

        verify(selectionSubSectionRepo).save(any(SyllabusesSelectionsubsection.class));
        verify(subSectionAttributeValueRepo).saveAll(any());
    }

    @Test
    void selectionStrategy_initNewData_resolvesAttributeGroup() {
        SyllabusesTemplateselectionsubsection tplSel = new SyllabusesTemplateselectionsubsection(4L);
        tplSel.setAttributeGroupId(7);
        SyllabusesAttributegroup group = new SyllabusesAttributegroup(7L);
        when(templateSelectionRepo.findById(4L)).thenReturn(Optional.of(tplSel));
        when(attributeGroupRepo.findById(7L)).thenReturn(Optional.of(group));

        selectionStrategy.initNewData(4L, new SyllabusesSubsection(71L));

        ArgumentCaptor<SyllabusesSelectionsubsection> captor = ArgumentCaptor.forClass(SyllabusesSelectionsubsection.class);
        verify(selectionSubSectionRepo).save(captor.capture());
        assertSame(group, captor.getValue().getAttributeGroupId());
    }

    @Test
    void referenceStrategy_cloneAndInit_savesReferencePointer() {
        assertEquals("reference", referenceStrategy.getType());

        referenceStrategy.cloneData(1L, new SyllabusesSubsection(80L));
        referenceStrategy.initNewData(2L, new SyllabusesSubsection(81L));

        ArgumentCaptor<SyllabusesReferencesubsection> captor = ArgumentCaptor.forClass(SyllabusesReferencesubsection.class);
        verify(refRepo, org.mockito.Mockito.times(2)).save(captor.capture());
        assertEquals(80L, captor.getAllValues().get(0).getSubsectionPtrId());
        assertEquals(81L, captor.getAllValues().get(1).getSubsectionPtrId());
    }
}
