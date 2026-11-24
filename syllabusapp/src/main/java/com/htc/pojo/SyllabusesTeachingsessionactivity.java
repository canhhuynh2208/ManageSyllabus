package com.htc.pojo;

import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Lob;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.io.Serializable;

/**
 * Entity ánh xạ bảng syllabuses_teachingsessionactivity.
 */
@Entity
@Table(name = "syllabuses_teachingsessionactivity")
public class SyllabusesTeachingsessionactivity implements Serializable {

    private static final long serialVersionUID = 1L;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Basic(optional = false)
    @Column(name = "id")
    private Long id;

    @JoinColumn(name = "teaching_session_id", referencedColumnName = "id")
    @ManyToOne(optional = false)
    private SyllabusesTeachingsession teachingSessionId;

    @JoinColumn(name = "activity_type_id", referencedColumnName = "id")
    @ManyToOne(optional = false)
    private SyllabusesTeachingactivitytype activityTypeId;

    @Lob
    @Column(name = "content")
    private String content;

    @Basic(optional = false)
    @Column(name = "hours")
    private double hours;

    public SyllabusesTeachingsessionactivity() {
    }

    public SyllabusesTeachingsessionactivity(Long id) {
        this.id = id;
    }

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public SyllabusesTeachingsession getTeachingSessionId() {
        return teachingSessionId;
    }

    public void setTeachingSessionId(SyllabusesTeachingsession teachingSessionId) {
        this.teachingSessionId = teachingSessionId;
    }

    public SyllabusesTeachingactivitytype getActivityTypeId() {
        return activityTypeId;
    }

    public void setActivityTypeId(SyllabusesTeachingactivitytype activityTypeId) {
        this.activityTypeId = activityTypeId;
    }

    public String getContent() {
        return content;
    }

    public void setContent(String content) {
        this.content = content;
    }

    public double getHours() {
        return hours;
    }

    public void setHours(double hours) {
        this.hours = hours;
    }

    @Override
    public int hashCode() {
        return id != null ? id.hashCode() : 0;
    }

    @Override
    public boolean equals(Object object) {
        if (!(object instanceof SyllabusesTeachingsessionactivity)) {
            return false;
        }
        SyllabusesTeachingsessionactivity other = (SyllabusesTeachingsessionactivity) object;
        return (this.id != null || other.id == null) && (this.id == null || this.id.equals(other.id));
    }

    @Override
    public String toString() {
        return "com.htc.pojo.SyllabusesTeachingsessionactivity[ id=" + id + " ]";
    }
}
