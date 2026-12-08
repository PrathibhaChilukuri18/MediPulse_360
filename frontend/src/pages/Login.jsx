import { useState } from "react";

import {
  Activity,
  ShieldCheck,
  BrainCircuit,
  UserRound,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowRight,
  AlertCircle,
  LoaderCircle,
  Hospital,
} from "lucide-react";

import { login } from "../api";
import "./Login.css";

export default function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (!username.trim() || !password) {
      setError("Please enter your username and password.");
      return;
    }

    setLoading(true);

    try {
      const user = await login(username.trim(), password);
      setPassword("");

      onLogin({
        username: user.username,
        full_name: user.full_name,
        role: user.role,
      });
    } catch (err) {
      if (err.response?.status === 401) {
        setError("Invalid username or password.");
      } else if (!err.response) {
        setError(
          "Unable to connect to the server. Please try again."
        );
      } else {
        setError("Sign-in failed. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  const features = [
    {
      icon: Activity,
      title: "Operational Intelligence",
      description:
        "Monitor patient flow, hospital capacity and performance.",
    },
    {
      icon: BrainCircuit,
      title: "Predictive Analytics",
      description:
        "Anticipate demand, operational risks and resource needs.",
    },
    {
      icon: ShieldCheck,
      title: "Secure Access",
      description:
        "Role-based access to your authorized hospital workspace.",
    },
  ];

  return (
    <main className="login-page">

      <section className="login-brand-panel">

        <div className="login-decoration decoration-one" />
        <div className="login-decoration decoration-two" />

        <div className="login-brand">
          <div className="login-brand-icon">
            <Activity size={30} strokeWidth={2.4} />
          </div>

          <div>
            <h2>MediPulse 360</h2>
            <span>HEALTHCARE INTELLIGENCE</span>
          </div>
        </div>

        <div className="login-brand-content">

          <div className="login-eyebrow">
            <Hospital size={15} />
            INTELLIGENT HOSPITAL OPERATIONS
          </div>

          <h1>
            Better insights.
            <br />
            Smarter decisions.
            <br />
            <span>Better care.</span>
          </h1>

          <p className="login-brand-description">
            A unified healthcare intelligence platform
            connecting hospital operations, patient analytics
            and predictive decision-making.
          </p>

          <div className="login-features">

            {features.map((feature) => {
              const Icon = feature.icon;

              return (
                <div
                  className="login-feature"
                  key={feature.title}
                >
                  <div className="login-feature-icon">
                    <Icon size={22} />
                  </div>

                  <div>
                    <h3>{feature.title}</h3>
                    <p>{feature.description}</p>
                  </div>
                </div>
              );
            })}

          </div>
        </div>

        <footer className="login-brand-footer">
          <span>MediPulse 360</span>
          <span>Hospital Command Center</span>
        </footer>

      </section>

      <section className="login-form-panel">

        <div className="login-form-wrapper">

          <div className="login-security-icon">
            <ShieldCheck size={30} />
          </div>

          <h2>Welcome back</h2>

          <p className="login-form-description">
            Sign in to your hospital workspace.
          </p>

          <form
            className="login-form"
            onSubmit={handleSubmit}
          >

            {error && (
              <div
                className="login-error"
                role="alert"
              >
                <AlertCircle size={18} />
                <span>{error}</span>
              </div>
            )}

            <div className="login-field">

              <label htmlFor="username">
                Username
              </label>

              <div className="login-input-wrapper">
                <UserRound size={19} />

                <input
                  id="username"
                  type="text"
                  placeholder="Enter your username"
                  value={username}
                  onChange={(event) =>
                    setUsername(event.target.value)
                  }
                  autoComplete="username"
                  disabled={loading}
                  required
                />
              </div>

            </div>

            <div className="login-field">

              <label htmlFor="password">
                Password
              </label>

              <div className="login-input-wrapper">
                <LockKeyhole size={19} />

                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) =>
                    setPassword(event.target.value)
                  }
                  autoComplete="current-password"
                  disabled={loading}
                  required
                />

                <button
                  type="button"
                  className="password-toggle"
                  onClick={() =>
                    setShowPassword(!showPassword)
                  }
                  aria-label={
                    showPassword
                      ? "Hide password"
                      : "Show password"
                  }
                >
                  {showPassword
                    ? <EyeOff size={19} />
                    : <Eye size={19} />}
                </button>

              </div>

            </div>

            <button
              className="login-submit"
              type="submit"
              disabled={loading}
            >
              {loading ? (
                <>
                  <LoaderCircle
                    size={19}
                    className="login-spinner"
                  />
                  Signing in...
                </>
              ) : (
                <>
                  Sign in securely
                  <ArrowRight size={19} />
                </>
              )}
            </button>

          </form>

          <div className="login-security-note">
            <LockKeyhole size={15} />
            Authorized personnel only
          </div>

          <p className="login-access-note">
            For account access, contact your system
            administrator.
          </p>

        </div>

        <footer className="login-form-footer">
          © {new Date().getFullYear()} MediPulse 360.
          Healthcare Analytics Platform.
        </footer>

      </section>

    </main>
  );
}