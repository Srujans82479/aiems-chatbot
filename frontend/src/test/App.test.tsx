import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import App from '@/App';

describe('AIEMS Homepage Reconstruction', () => {
  it('renders official branding, hero, admission, BVVS, discover more, video tour, and footer', () => {
    render(<App />);

    expect(
      screen.getByRole('heading', {
        name: /Amruta Institute of Engineering & Management Sciences/i,
      }),
    ).toBeInTheDocument();

    expect(screen.getByRole('heading', { name: /Apply for Admission/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'BVVS' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Discover More/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Video Tour in AIEMS/i })).toBeInTheDocument();
    expect(screen.getByText(/principal@aiems\.edu\.in/i, { selector: 'footer a' })).toBeInTheDocument();
  });

  it('switches institutional info tabs between Why Choose AIEMS?, Vision, Mission, and Practices', async () => {
    const user = userEvent.setup();
    render(<App />);

    expect(screen.getByText(/AIEMS – Toyota Centre of Excellence/i)).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Vision' }));
    expect(
      screen.getByText(/engineering Institution of global standards/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Mission' }));
    expect(
      screen.getByText(/redefine engineering education to fulfill tomorrow/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Practices' }));
    expect(screen.getByText(/Evening Prep Classes/i)).toBeInTheDocument();
    expect(screen.getByText(/Project-Based Learning/i)).toBeInTheDocument();
  });

  it('links navigation items to official aiems.edu.in destinations', () => {
    render(<App />);
    const admissionLink = screen.getByRole('link', { name: 'Apply Now' });
    expect(admissionLink).toHaveAttribute('href', 'https://aiems.in8.nopaperforms.com/');

    const tourLink = screen.getByRole('link', { name: /Video Tour in AIEMS/i });
    expect(tourLink.getAttribute('href')).toContain('easytourz.com');
  });
});
