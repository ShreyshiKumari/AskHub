import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { LogOut, MessageSquareCode, Plus, Search, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [query, setQuery] = useState(searchParams.get("q") || "");

  useEffect(() => {
    setQuery(searchParams.get("q") || "");
  }, [searchParams]);

  const handleSearch = (e) => {
    e.preventDefault();
    const trimmed = query.trim();
    const params = new URLSearchParams();
    if (trimmed) params.set("q", trimmed);
    const activeTag = searchParams.get("tag");
    if (activeTag) params.set("tag", activeTag);
    navigate(`/${params.toString() ? `?${params.toString()}` : ""}`);
  };

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  return (
    <header className="navbar">
      <div className="navbar-inner container">
        <Link to="/" className="brand">
          <span className="brand-icon">
            <MessageSquareCode size={20} />
          </span>
          <span className="brand-text">
            Ask<strong>Hub</strong>
          </span>
        </Link>

        <form className="nav-search" onSubmit={handleSearch}>
          <Search size={16} className="nav-search-icon" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search questions, errors, libraries..."
            aria-label="Search questions"
          />
        </form>

        <nav className="nav-actions">
          <Link to="/ask" className="btn btn-primary btn-sm">
            <Plus size={16} />
            <span>Ask Question</span>
          </Link>

          {user ? (
            <div className="nav-user">
              <span className="user-pill" title={user.email}>
                <User size={14} />
                <span>{user.username}</span>
              </span>
              <button type="button" className="btn btn-ghost btn-sm" onClick={handleLogout} title="Log out">
                <LogOut size={15} />
                <span className="hide-mobile">Logout</span>
              </button>
            </div>
          ) : (
            <div className="nav-auth-links">
              <Link to="/login" className="btn btn-ghost btn-sm">
                Log in
              </Link>
              <Link to="/register" className="btn btn-secondary btn-sm">
                Sign up
              </Link>
            </div>
          )}
        </nav>
      </div>
    </header>
  );
}
