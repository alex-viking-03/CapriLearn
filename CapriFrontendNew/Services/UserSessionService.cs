using CapriFrontendNew.Models.Authentication;
using System;
using System.Collections.Generic;
using System.Text;

namespace CapriFrontendNew.Services
{
    public class UserSessionService
    {
        public UserResponse? CurrentUser { get; private set; }
        public bool IsAuthenticated => CurrentUser != null;

        public void SignIn(UserResponse user)
        {
            CurrentUser = user;
        }

        public void SignOut(UserResponse user)
        {
            CurrentUser = null;
        }
    }
}
