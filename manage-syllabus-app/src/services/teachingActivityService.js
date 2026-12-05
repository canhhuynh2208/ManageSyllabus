import { authApis, endpoints } from "../config/Apis";

const TeachingActivityService = {
  getScheduleGroups: async () => {
    const res = await authApis().get(endpoints["schedule-groups"]);
    return Array.isArray(res.data) ? res.data : [];
  },
};

export default TeachingActivityService;
