/*
 * Click nbfs://nbhost/SystemFileSystem/Templates/Licenses/license-default.txt to change this license
 * Click nbfs://nbhost/SystemFileSystem/Templates/Classes/Class.java to edit this template
 */
package com.htc.strategy;

import com.htc.pojo.SyllabusesSubsection;
import com.htc.pojo.SyllabusesTemplatetextsubsection;
import com.htc.pojo.SyllabusesTextsubsection;
import com.htc.repository.TemplateTextRepository;
import com.htc.repository.TextSubSectionRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

/**
 *
 * @author Admin
 */
@Component
public class TextSubSectionStrategy implements CustomSubSectionStrategy {

    @Autowired
    private TextSubSectionRepository textSubSectionRepo;
    
    @Autowired
    private TemplateTextRepository templateTextRepo;

    @Override
    public String getType() {
        return "text";
    }

    @Override
    public void cloneData(Long oldSubId, SyllabusesSubsection savedNewSub) {
        cloneData(oldSubId, null, savedNewSub);
    }

    /**
     * Clone nội dung text từ đề cương cũ, đồng thời ưu tiên display_mode và place_holder từ template mới.
     *
     * @param oldSubId ID tiểu mục cũ
     * @param newTplSubId ID tiểu mục trên template mới
     * @param savedNewSub tiểu mục đích đã lưu
     */
    @Override
    public void cloneData(Long oldSubId, Long newTplSubId, SyllabusesSubsection savedNewSub) {
        SyllabusesTextsubsection oldText = this.textSubSectionRepo.findById(oldSubId)
            .orElseThrow(() -> new RuntimeException(
                "Lỗi Clone Data: Không tìm thấy bản ghi SyllabusesTextsubsection với ID = [" + oldSubId + "]"
            ));
        SyllabusesTemplatetextsubsection newTplText = newTplSubId != null
            ? this.templateTextRepo.findById(newTplSubId).orElse(null)
            : null;

        SyllabusesTextsubsection newText = new SyllabusesTextsubsection();
        newText.setSubsectionPtrId(savedNewSub.getId());
        newText.setContent(oldText.getContent());
        newText.setDisplayMode(resolveDisplayMode(newTplText, oldText));
        newText.setPlaceHolder(resolvePlaceHolder(newTplText, oldText));

        this.textSubSectionRepo.save(newText);
    }

    /**
     * Khởi tạo dữ liệu text mặc định cho tiểu mục mới thêm từ template.
     *
     * @param subId ID tiểu mục trên template
     * @param newSub tiểu mục đích trên đề cương mới
     */
    @Override
    public void initNewData(Long subId, SyllabusesSubsection newSub) {
        SyllabusesTemplatetextsubsection subText = this.templateTextRepo.findById(subId).orElse(null);
        if (subText == null) {
            return;
        }
        SyllabusesTextsubsection textSub = new SyllabusesTextsubsection();
        textSub.setSubsectionPtrId(newSub.getId());
        textSub.setContent("");
        textSub.setDisplayMode(hasText(subText.getDisplayMode()) ? subText.getDisplayMode() : "textarea");
        textSub.setPlaceHolder(hasText(subText.getPlaceHolder()) ? subText.getPlaceHolder() : "");
        this.textSubSectionRepo.save(textSub);
    }

    private String resolveDisplayMode(SyllabusesTemplatetextsubsection newTplText, SyllabusesTextsubsection oldText) {
        if (newTplText != null && hasText(newTplText.getDisplayMode())) {
            return newTplText.getDisplayMode();
        }
        if (hasText(oldText.getDisplayMode())) {
            return oldText.getDisplayMode();
        }
        return "textarea";
    }

    private String resolvePlaceHolder(SyllabusesTemplatetextsubsection newTplText, SyllabusesTextsubsection oldText) {
        if (newTplText != null && hasText(newTplText.getPlaceHolder())) {
            return newTplText.getPlaceHolder();
        }
        return hasText(oldText.getPlaceHolder()) ? oldText.getPlaceHolder() : "";
    }

    private boolean hasText(String value) {
        return value != null && !value.isBlank();
    }

}
