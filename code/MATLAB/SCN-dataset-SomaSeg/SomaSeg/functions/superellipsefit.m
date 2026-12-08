function MskSet_final = superellipsefit(MskSet)
    MskSet_final = zeros(size(MskSet));
    for idx = 1:size(MskSet,3)
        mask = MskSet(:,:,idx);
        % load('mask.mat');
        mask = double(mask);
        B=bwboundaries(mask);
        stats = regionprops(mask);
        tempBound = stats.BoundingBox;

        for k = 1:length(B)
            boundary = B{k};
        end%整个循环表示的是找边儿
        F=@(p,x)SE(p,x);   %构建超椭圆函数
        x=[];
        x(:,1)=boundary(:,2); x(:,2)=boundary(:,1);
        % p0 = [round(tempBound(3)/2)+8, round(tempBound(4)/2)+8, 0.5, 0.5, -1, round(tempBound(1)+round(tempBound(3)/2)), round(tempBound(2)+round(tempBound(4)/2)) ];%拟合初始值
        p0 = [round(tempBound(3)/2), round(tempBound(4)/2), 0.1, 0.1, 1, round(tempBound(1)+round(tempBound(3)/2)), round(tempBound(2)+round(tempBound(4)/2)) ];%拟合初始值
        N=length(x(:,1));
        y=zeros(N,1);
        p=lsqcurvefit(F,p0,x,y);% 拟合参数
        %% 判断拟合参数是否正确
        set(gca,'xaxislocation','top','yaxislocation','left','ydir','reverse') % 调整坐标轴0点的位置
        xmin = 0; xmax = size(mask,2);
        ymin = 0; ymax = size(mask,1);
        t = linspace(-pi, pi, 200);
        A=superellipse(t,p(1),p(2),2,p(3),p(4),p(5),p(6),p(7)); %按照拟合的参数绘制超椭圆
        A1=A(:,1);
        A2=A(:,2);
        A2(A2<0.5)=0.5;
        A2(A2>size(mask,2))=size(mask,2);
        output = roipoly(mask,A1,A2);
        MskSet_final(:,:,idx ) = output;
    end

end

