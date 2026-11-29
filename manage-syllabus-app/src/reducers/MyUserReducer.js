import cookies from "react-cookies";

const myUserReducer = (current, action) => {
  switch (action.type) {
    case "login":
      return action.payload;
    case "logout":
      cookies.remove("token", {path: "/"});
      cookies.remove("refresh_token", {path: "/"});
      cookies.remove("refreshToken", {path: "/"});
      cookies.remove("user", {path: "/"});
      return null;
    default:
      return current;
  }
};

export default myUserReducer;
