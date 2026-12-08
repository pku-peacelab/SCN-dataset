function y=SE(p,x)
%y=abs((1./(p(3)*x(:,2)/p(1)+1)).*(x(:,1))./p(1)).^p(4)+abs(x(:,2)./p(2)).^p(4)-1;
% p(5)=-p(5)/180*pi;

%% 平移
xx=x(:,1)-p(6);
yy=x(:,2)-p(7);
%% 旋转
p(5)=p(5)*pi/180;
x1=xx.*cos(p(5))-yy.*sin(p(5));
y1=xx.*sin(p(5))+yy.*cos(p(5));


% %% 沿y轴凹陷
% m=sqrt(x1.^2+(p(2)/p(4)-y1).^2);
% Sign=sign(y1-p(2)/p(4)); %判断正负
% fan=find(Sign==1);
% 
% x2=asin(x1./m).*m;
% x2(fan)=sign(x2(fan)).*(pi-abs(asin(x1(fan)./m(fan)))).*m(fan);
% %
% %Y=atan(abs(x1)./abs(p(2)/p(4)-y1));
% %
% %
% % y3=p(2)/p(4)-sign(y2-p(2)/p(4)).*((p(2)/p(4)-y2)./cos(Y));
% 
% y2=(p(2)/p(4))-abs(m);


% %% 沿y轴变尖
% x3=x2./(p(3).*y2./p(2)+1);
% y3=y2;
%% 沿y轴变尖
x3=x1 + 0*p(3)/p(2);
y3=y1;



% x3=x2.*cos(p(5))-y2.*sin(p(5));
% y3=x2.*sin(p(5))+y2.*cos(p(5));

%% 标准椭圆公式
y=abs(x3./p(1)).^2+abs(y3./p(2)).^2-1;

end
