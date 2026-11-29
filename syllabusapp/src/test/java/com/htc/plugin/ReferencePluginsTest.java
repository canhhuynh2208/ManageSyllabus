package com.htc.plugin;

import com.htc.context.SyllabusCloneContext;
import com.htc.pojo.SyllabusesAssessment;
import com.htc.pojo.SyllabusesCloploassociation;
import com.htc.pojo.SyllabusesCourselearningoutcome;
import com.htc.pojo.SyllabusesCourseobjective;
import com.htc.pojo.SyllabusesCourseobjectiveprogrammelearningoutcome;
import com.htc.pojo.SyllabusesMethod;
import com.htc.pojo.SyllabusesMethodcourselearningoutcome;
import com.htc.pojo.SyllabusesSyllabus;
import com.htc.pojo.SyllabusesSyllabuslearningmaterial;
import com.htc.pojo.SyllabusesTeachingsession;
import com.htc.pojo.SyllabusesTeachingsessionactivity;
import com.htc.pojo.SyllabusesTeachingsessionassessment;
import com.htc.pojo.SyllabusesTeachingsessioncourselearningoutcome;
import com.htc.pojo.SyllabusesTeachingsessionlearningmaterial;
import com.htc.repository.AssessmentRepository;
import com.htc.repository.CloPloRepo;
import com.htc.repository.CourseLearningOutcomeRepository;
import com.htc.repository.CourseObjectiveAndProgrammeLearningOutcomeRepository;
import com.htc.repository.CourseObjectiveRepository;
import com.htc.repository.MethodCloRepository;
import com.htc.repository.MethodRepository;
import com.htc.repository.SessionActivityRepository;
import com.htc.repository.SessionAssessmentRepository;
import com.htc.repository.SessionCloRepository;
import com.htc.repository.SessionMaterialRepository;
import com.htc.repository.SyllabusLearningMaterialRepository;
import com.htc.repository.TeachingSessionRepository;
import java.util.Collections;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ReferencePluginsTest {

    @Mock private CourseObjectiveRepository coRepo;
    @Mock private CourseLearningOutcomeRepository cloRepo;
    @Mock private CourseObjectiveAndProgrammeLearningOutcomeRepository coPloRepo;
    @Mock private CloPloRepo cloPloRepo;
    @InjectMocks private CourseObjectivePlugin coPlugin;

    @Mock private SyllabusLearningMaterialRepository syllabusMaterialRepo;
    @InjectMocks private LearningMaterialPlugin learningMaterialPlugin;

    @Mock private AssessmentRepository assessmentRepo;
    @Mock private MethodRepository methodRepo;
    @Mock private MethodCloRepository methodCloRepo;
    @InjectMocks private AssessmentPlugin assessmentPlugin;

    @Mock private TeachingSessionRepository sessionRepo;
    @Mock private SessionActivityRepository sessionActivityRepo;
    @Mock private SessionCloRepository sessionCloRepo;
    @Mock private SessionAssessmentRepository sessionAssessmentRepo;
    @Mock private SessionMaterialRepository sessionMaterialRepo;
    @InjectMocks private TeachingSessionPlugin teachingSessionPlugin;

    @Test
    void registryAndNoOpPlugins_haveExpectedReferenceCodes() {
        CreditPlugin credit = new CreditPlugin();
        LecturerInfoPlugin lecturer = new LecturerInfoPlugin();
        RequirementSubjectPlugin reqSub = new RequirementSubjectPlugin();
        CourseLearningOutcomePlugin cloOnly = new CourseLearningOutcomePlugin();

        ReferencePluginRegistry registry = new ReferencePluginRegistry(
                List.of(credit, lecturer, reqSub, cloOnly, coPlugin, learningMaterialPlugin, assessmentPlugin, teachingSessionPlugin)
        );

        assertSame(credit, registry.get("credit"));
        assertSame(lecturer, registry.get("lecturer_info"));
        assertSame(reqSub, registry.get("requirement_subject"));
        assertSame(cloOnly, registry.get("course_learning_outcomes"));
        assertSame(coPlugin, registry.get("objective_outcomes"));
        assertSame(learningMaterialPlugin, registry.get("learning_material"));
        assertSame(assessmentPlugin, registry.get("assessment_method"));
        assertSame(teachingSessionPlugin, registry.get("teaching_sessions"));
        assertNull(registry.get("nonexistent"));
    }

    @Test
    void courseObjectivePlugin_clonesHierarchyAndPopulatesCloContext() {
        SyllabusesSyllabus oldSyl = new SyllabusesSyllabus(1L);
        SyllabusesSyllabus newSyl = new SyllabusesSyllabus(2L);
        SyllabusCloneContext context = new SyllabusCloneContext();

        SyllabusesCourseobjective oldCo = new SyllabusesCourseobjective(10L);
        oldCo.setContent("CO1");
        oldCo.setPosition(1);
        when(coRepo.findBySyllabusIdId(1L)).thenReturn(List.of(oldCo));
        when(coRepo.save(any())).thenAnswer(inv -> {
            SyllabusesCourseobjective saved = inv.getArgument(0);
            saved.setId(110L);
            return saved;
        });

        SyllabusesCourseobjectiveprogrammelearningoutcome oldCoPlo = new SyllabusesCourseobjectiveprogrammelearningoutcome();
        when(coPloRepo.findByCourseObjectiveIdId(10L)).thenReturn(List.of(oldCoPlo));

        SyllabusesCourselearningoutcome oldClo = new SyllabusesCourselearningoutcome(20L);
        oldClo.setContent("CLO1");
        oldClo.setPosition(1);
        when(cloRepo.findByCourseObjectiveIdId(10L)).thenReturn(List.of(oldClo));
        when(cloRepo.save(any())).thenAnswer(inv -> {
            SyllabusesCourselearningoutcome saved = inv.getArgument(0);
            saved.setId(220L);
            return saved;
        });

        SyllabusesCloploassociation oldCloPlo = new SyllabusesCloploassociation();
        oldCloPlo.setRating(3);
        when(cloPloRepo.findByCloIdId(20L)).thenReturn(List.of(oldCloPlo));

        coPlugin.processSpecificData(oldSyl, newSyl, context);

        verify(coPloRepo).saveAll(any());
        verify(cloPloRepo).saveAll(any());
        assertEquals(220L, context.getCloIdMap().get(oldClo).getId());
    }

    @Test
    void learningMaterialPlugin_emptyList_returnsWithoutSaving() {
        SyllabusesSyllabus oldSyl = new SyllabusesSyllabus(1L);
        SyllabusesSyllabus newSyl = new SyllabusesSyllabus(2L);
        when(syllabusMaterialRepo.findBySyllabusId(oldSyl)).thenReturn(Collections.emptyList());

        learningMaterialPlugin.processSpecificData(oldSyl, newSyl, new SyllabusCloneContext());

        verify(syllabusMaterialRepo, never()).saveAll(any());
    }

    @Test
    void learningMaterialPlugin_withItems_clonesAll() {
        SyllabusesSyllabus oldSyl = new SyllabusesSyllabus(1L);
        SyllabusesSyllabus newSyl = new SyllabusesSyllabus(2L);
        SyllabusesSyllabuslearningmaterial oldMat = new SyllabusesSyllabuslearningmaterial();
        when(syllabusMaterialRepo.findBySyllabusId(oldSyl)).thenReturn(List.of(oldMat));

        learningMaterialPlugin.processSpecificData(oldSyl, newSyl, new SyllabusCloneContext());

        verify(syllabusMaterialRepo).saveAll(any());
    }

    @Test
    void assessmentPlugin_clonesAssessmentsMethodsAndRemapsCloFromContext() {
        SyllabusesSyllabus oldSyl = new SyllabusesSyllabus(1L);
        SyllabusesSyllabus newSyl = new SyllabusesSyllabus(2L);
        SyllabusCloneContext context = new SyllabusCloneContext();
        SyllabusesCourselearningoutcome oldClo = new SyllabusesCourselearningoutcome(20L);
        SyllabusesCourselearningoutcome newClo = new SyllabusesCourselearningoutcome(220L);
        context.addCloMapping(oldClo, newClo);

        SyllabusesAssessment oldAss = new SyllabusesAssessment(30L);
        when(assessmentRepo.findBySyllabusIdId(1L)).thenReturn(List.of(oldAss));
        when(assessmentRepo.save(any())).thenAnswer(inv -> {
            SyllabusesAssessment saved = inv.getArgument(0);
            saved.setId(330L);
            return saved;
        });

        SyllabusesMethod oldMethod = new SyllabusesMethod(40L);
        oldMethod.setName("Giữa kỳ");
        oldMethod.setWeight(30);
        when(methodRepo.findByAssessmentIdId(30L)).thenReturn(List.of(oldMethod));
        when(methodRepo.save(any())).thenAnswer(inv -> {
            SyllabusesMethod saved = inv.getArgument(0);
            saved.setId(440L);
            return saved;
        });

        SyllabusesMethodcourselearningoutcome oldMap = new SyllabusesMethodcourselearningoutcome();
        oldMap.setCloId(oldClo);
        when(methodCloRepo.findByMethodIdId(40L)).thenReturn(List.of(oldMap));

        assessmentPlugin.processSpecificData(oldSyl, newSyl, context);

        assertEquals(330L, context.getAssessmentIdMap().get(oldAss).getId());
        @SuppressWarnings("unchecked")
        ArgumentCaptor<List<SyllabusesMethodcourselearningoutcome>> captor = ArgumentCaptor.forClass(List.class);
        verify(methodCloRepo).saveAll(captor.capture());
        assertSame(newClo, captor.getValue().get(0).getCloId());
    }

    @Test
    void teachingSessionPlugin_clonesSessionsActivitiesAndRemapsCloAndAssessment() {
        SyllabusesSyllabus oldSyl = new SyllabusesSyllabus(1L);
        SyllabusesSyllabus newSyl = new SyllabusesSyllabus(2L);
        SyllabusCloneContext context = new SyllabusCloneContext();

        SyllabusesCourselearningoutcome oldClo = new SyllabusesCourselearningoutcome(20L);
        SyllabusesCourselearningoutcome newClo = new SyllabusesCourselearningoutcome(220L);
        context.addCloMapping(oldClo, newClo);

        SyllabusesAssessment oldAss = new SyllabusesAssessment(30L);
        SyllabusesAssessment newAss = new SyllabusesAssessment(330L);
        context.addAssessmentMapping(oldAss, newAss);

        SyllabusesTeachingsession oldSession = new SyllabusesTeachingsession(50L);
        oldSession.setSessionNo(1);
        oldSession.setContent("Buổi 1");
        when(sessionRepo.findBySyllabusId(oldSyl)).thenReturn(List.of(oldSession));
        when(sessionRepo.save(any())).thenAnswer(inv -> {
            SyllabusesTeachingsession saved = inv.getArgument(0);
            saved.setId(550L);
            return saved;
        });

        SyllabusesTeachingsessionactivity oldAct = new SyllabusesTeachingsessionactivity();
        oldAct.setName("Thảo luận");
        when(sessionActivityRepo.findByTeachingSessionId(oldSession)).thenReturn(List.of(oldAct));

        SyllabusesTeachingsessioncourselearningoutcome oldSClo = new SyllabusesTeachingsessioncourselearningoutcome();
        oldSClo.setCloId(oldClo);
        when(sessionCloRepo.findByTeachingSessionId(oldSession)).thenReturn(List.of(oldSClo));

        SyllabusesTeachingsessionassessment oldSAss = new SyllabusesTeachingsessionassessment();
        oldSAss.setAssessmentId(oldAss);
        when(sessionAssessmentRepo.findByTeachingSessionId(oldSession)).thenReturn(List.of(oldSAss));

        SyllabusesTeachingsessionlearningmaterial oldSMat = new SyllabusesTeachingsessionlearningmaterial();
        when(sessionMaterialRepo.findByTeachingSessionId(oldSession)).thenReturn(List.of(oldSMat));

        teachingSessionPlugin.processSpecificData(oldSyl, newSyl, context);

        verify(sessionActivityRepo).saveAll(any());
        verify(sessionMaterialRepo).saveAll(any());

        @SuppressWarnings("unchecked")
        ArgumentCaptor<List<SyllabusesTeachingsessioncourselearningoutcome>> cloCaptor = ArgumentCaptor.forClass(List.class);
        verify(sessionCloRepo).saveAll(cloCaptor.capture());
        assertSame(newClo, cloCaptor.getValue().get(0).getCloId());

        @SuppressWarnings("unchecked")
        ArgumentCaptor<List<SyllabusesTeachingsessionassessment>> assCaptor = ArgumentCaptor.forClass(List.class);
        verify(sessionAssessmentRepo).saveAll(assCaptor.capture());
        assertSame(newAss, assCaptor.getValue().get(0).getAssessmentId());
    }
}
