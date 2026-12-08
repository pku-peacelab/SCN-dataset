function generateCellMap(inputpath,RoiSet_Select)
    % …Ë÷√≤Œ ˝
    MskSet = RoiSet_Select.MskSet;
    I0 = sum(MskSet,3);
    RoiSet = MskSet;

    cmap = colormap(cool(size(MskSet,3)));
    I = zeros(size(I0,1),size(I0,2),3);
    for i=1:size(MskSet,3)
        Msktmp = RoiSet(:,:,i);
        [xx,yy] = find(Msktmp==1);
        for ii=1:length(xx)
            for k=1:3
                I(xx(ii),yy(ii),k) = round(cmap(size(cmap,1)-i+1,k)*255);
            end
        end
    end
    for i=1:size(I,1)
        for j=1:size(I,2)
            sum0 = 0;
            for k=1:3
                sum0 = sum0 + I(i,j,k);
            end
            if sum0==0
                for k=1:3
                    I(i,j,k) = 255;
                end
            end
        end
    end
    I = uint8(I);
    imwrite(I,[inputpath,filesep,'CellMap.tif']);
end

