import { authApis, endpoints } from "../config/Apis";

const TeachingActivityService = {
  getActivityTypes: async () => {
    const res = await authApis().get(endpoints["teaching-activity-types"]);
    return Array.isArray(res.data) ? res.data : [];
  },

  getScheduleGroups: async () => {
    const res = await authApis().get(endpoints["schedule-groups"]);
    return Array.isArray(res.data) ? res.data : [];
  },
};

export default TeachingActivityService;
