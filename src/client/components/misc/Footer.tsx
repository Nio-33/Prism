import styled from '@emotion/styled';
import { Link } from 'react-router-dom';
import colors from 'client/styles/colors';

const StyledFooter = styled.footer`
  bottom: 0;
  width: 100%;
  text-align: center;
  padding: 0.5rem 0;
  background: ${colors.backgroundDarker};
  display: flex;
  justify-content: space-around;
  align-items: center;
  align-content: center;
  flex-wrap: wrap;
  opacity: 0.75;
  transition: all 0.2s ease-in-out;
  @media (min-width: 1024px) {
    justify-content: space-between;
  }
  &:hover {
    opacity: 1;
  }
  span {
    margin: 0 0.5rem;
    text-align: center;
  }
`;

const ALink = styled.a`
  color: ${colors.primary};
  font-weight: bold;
  border-radius: 4px;
  padding: 0.1rem;
  transition: all 0.2s ease-in-out;
  &:hover {
    background: ${colors.primary};
    color: ${colors.backgroundDarker};
    text-decoration: none;
  }
`;

const Footer = (props: { isFixed?: boolean }): JSX.Element => {
  const prismRepoUrl = 'https://github.com/Nio-33/Prism';
  const upstreamRepoUrl = 'https://github.com/lissy93/web-check';
  const upstreamAuthorUrl = 'https://aliciasykes.com';
  return (
    <StyledFooter style={props.isFixed ? { position: 'fixed' } : {}}>
      <span>
        <Link to="/about">Prism</Link> · view source at{' '}
        <ALink href={prismRepoUrl}>github.com/Nio-33/Prism</ALink>
      </span>
      <span>
        MIT licensed · forked from{' '}
        <ALink href={upstreamRepoUrl}>web-check</ALink> by{' '}
        <ALink href={upstreamAuthorUrl}>Alicia Sykes</ALink>
      </span>
    </StyledFooter>
  );
};

export default Footer;
